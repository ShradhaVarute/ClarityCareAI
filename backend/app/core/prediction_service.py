import joblib
from pathlib import Path
import numpy as np
import pandas as pd
from functools import lru_cache
from app.core.model_registry import get_model_paths
from app.core.feature_bounds import FEATURE_BOUNDS, INTEGER_FEATURES


@lru_cache(maxsize=None)
def load_disease_artifacts(disease_name: str):
    """Loads and caches a disease's model/scaler/explainer/features â€” loaded once, reused across requests."""
    import os

    if disease_name == "stroke" and os.getenv("USE_EXPERIMENTAL_STROKE_MODEL") == "1":
        candidate_dir = (
            Path(__file__).resolve().parents[3]
            / "ml_models" / "experiments" / "stroke_validated_candidate"
        )
        return {
            "model": joblib.load(candidate_dir / "model.joblib"),
            "imputer": joblib.load(candidate_dir / "imputer.joblib"),
            "scaler": joblib.load(candidate_dir / "scaler.joblib"),
            "explainer": joblib.load(candidate_dir / "explainer.joblib"),
            "feature_names": joblib.load(candidate_dir / "feature_names.joblib"),
            "experimental": True,
        }

    paths = get_model_paths(disease_name)
    return {
        "model": joblib.load(paths["model"]),
        "scaler": joblib.load(paths["scaler"]),
        "explainer": joblib.load(paths["explainer"]),
        "feature_names": joblib.load(paths["feature_names"]),
        "experimental": False,
    }


def run_prediction(disease_name: str, input_features: dict) -> dict:
    artifacts = load_disease_artifacts(disease_name)
    feature_names = artifacts["feature_names"]

    missing = [f for f in feature_names if f not in input_features]
    if missing:
        raise ValueError(f"Missing required features: {missing}")

    bounds = FEATURE_BOUNDS.get(disease_name, {})
    out_of_range = []

    for feature, (low, high) in bounds.items():
        value = input_features.get(feature)

        if value is None:
            out_of_range.append(f"{feature} must not be null")
            continue

        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            out_of_range.append(f"{feature} must be a number (got {value!r})")
            continue

        if not np.isfinite(numeric_value):
            out_of_range.append(f"{feature} must be a finite number (got {value!r})")
            continue

        if not (low <= numeric_value <= high):
            out_of_range.append(
                f"{feature} must be between {low} and {high} (got {value})"
            )
        elif (
            feature in INTEGER_FEATURES.get(disease_name, set())
            and not numeric_value.is_integer()
        ):
            out_of_range.append(
                f"{feature} must be an integer (got {value})"
            )

    if out_of_range:
        raise ValueError("Invalid input values: " + "; ".join(out_of_range))

    ordered_values = pd.DataFrame([[input_features[f] for f in feature_names]], columns=feature_names)
    model_values = ordered_values
    if artifacts.get("experimental"):
        model_values = artifacts["imputer"].transform(model_values)

    scaled = artifacts["scaler"].transform(model_values)
    raw_proba = artifacts["model"].predict_proba(scaled)[0][1]

    shap_values = artifacts["explainer"].shap_values(scaled)
    if isinstance(shap_values, list):
        values_for_positive_class = np.array(shap_values[1][0]).flatten()
    elif shap_values.ndim == 3:
        values_for_positive_class = shap_values[0, :, 1]
    else:
        values_for_positive_class = shap_values[0]
    values_for_positive_class = np.asarray(values_for_positive_class).flatten()

    if disease_name == "breast_cancer":
        # sklearn encodes class 1 = benign here â€” invert everything so
        # "1" consistently means "condition present" across all diseases
        prediction = int(raw_proba < 0.5)
        confidence = 1 - raw_proba
        values_for_positive_class = -values_for_positive_class
    else:
        threshold = (
            0.15
            if artifacts.get("experimental") and disease_name == "stroke"
            else 0.5
        )
        prediction = int(raw_proba >= threshold)
        confidence = raw_proba

    explanation = sorted(
        [
            {"feature": f, "shap_value": float(v), "input_value": input_features[f]}
            for f, v in zip(feature_names, values_for_positive_class)
        ],
        key=lambda x: abs(x["shap_value"]),
        reverse=True,
    )

    return {
        "prediction": prediction,
        "confidence": float(confidence),
        "explanation": explanation,
    }

