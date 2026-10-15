import re
from pathlib import Path

from app.core.feature_bounds import FEATURE_BOUNDS


FRONTEND_CONFIG = (
    Path(__file__).resolve().parents[2]
    / "frontend"
    / "src"
    / "config"
    / "diseaseConfigs.js"
)


def test_frontend_and_backend_feature_bounds_match():
    source = FRONTEND_CONFIG.read_text(encoding="utf-8")

    sections = list(
        re.finditer(
            r'^\s{2}([a-z_]+): \{\n\s{4}label:',
            source,
            re.MULTILINE,
        )
    )

    frontend_bounds = {}

    for index, match in enumerate(sections):
        disease = match.group(1)
        end = (
            sections[index + 1].start()
            if index + 1 < len(sections)
            else source.find("\n};", match.start())
        )
        section = source[match.start():end]

        fields = {}
        pattern = (
            r'\{\s*name:\s*"([^"]+)"[^{}]*?'
            r'\bmin:\s*(-?\d+(?:\.\d+)?),\s*'
            r'max:\s*(-?\d+(?:\.\d+)?)\s*\}'
        )

        for field in re.finditer(pattern, section):
            name = field.group(1)
            fields[name] = (float(field.group(2)), float(field.group(3)))

        frontend_bounds[disease] = fields

    errors = []

    for disease, backend_fields in FEATURE_BOUNDS.items():
        frontend_fields = frontend_bounds.get(disease)

        if frontend_fields is None:
            errors.append(f"{disease}: missing frontend configuration")
            continue

        missing = set(backend_fields) - set(frontend_fields)
        extra = set(frontend_fields) - set(backend_fields)

        if missing:
            errors.append(f"{disease}: missing frontend fields: {sorted(missing)}")
        if extra:
            errors.append(f"{disease}: extra frontend fields: {sorted(extra)}")

        for name in set(backend_fields) & set(frontend_fields):
            backend_range = tuple(map(float, backend_fields[name]))
            frontend_range = frontend_fields[name]

            if backend_range != frontend_range:
                errors.append(
                    f"{disease}.{name}: backend={backend_range}, "
                    f"frontend={frontend_range}"
                )

    extra_diseases = set(frontend_bounds) - set(FEATURE_BOUNDS)
    if extra_diseases:
        errors.append(f"Extra frontend diseases: {sorted(extra_diseases)}")

    assert not errors, "\n".join(errors)
