def test_heart_disease_prediction(client):
    client.post("/auth/register", json={
        "email": "predictpatient@example.com",
        "password": "TestPass123!",
        "full_name": "Predict Patient",
        "role": "patient",
    })
    login_response = client.post("/auth/login", json={
        "email": "predictpatient@example.com",
        "password": "TestPass123!",
    })
    token = login_response.json()["access_token"]

    response = client.post(
        "/predictions/heart_disease",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "features": {
                "age": 55, "sex": 1, "cp": 3, "trestbps": 130, "chol": 250,
                "fbs": 0, "restecg": 0, "thalach": 150, "exang": 0,
                "oldpeak": 1.5, "slope": 1, "ca": 0, "thal": 3,
            },
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "prediction" in data
    assert "explanation" in data
    assert len(data["explanation"]) > 0

def test_patient_cannot_access_another_patients_prediction_or_report(
    client, db_session
):
    from app.models.user import User
    from app.models.patient import Patient
    from app.models.prediction import Prediction
    from app.core.security import hash_password

    # Create two independent patient accounts directly in the test database.
    user_a = User(
        email="idor_patient_a@example.com",
        hashed_password=hash_password("TestPass123!"),
        role="patient",
    )
    user_b = User(
        email="idor_patient_b@example.com",
        hashed_password=hash_password("TestPass123!"),
        role="patient",
    )
    db_session.add_all([user_a, user_b])
    db_session.commit()
    db_session.refresh(user_a)
    db_session.refresh(user_b)

    # Create the patient profiles expected by the prediction routes.
    patient_a = Patient(user_id=user_a.id, full_name="Patient A")
    patient_b = Patient(user_id=user_b.id, full_name="Patient B")
    db_session.add_all([patient_a, patient_b])
    db_session.commit()
    db_session.refresh(patient_a)

    # Create a prediction belonging only to Patient A.
    prediction = Prediction(
        patient_id=patient_a.id,
        input_features={"age": 55},
        predicted_disease="heart_disease",
        confidence_score="0.8",
        model_version="v1",
    )
    db_session.add(prediction)
    db_session.commit()
    db_session.refresh(prediction)

    # Authenticate as Patient B.
    login = client.post(
        "/auth/login",
        json={
            "email": "idor_patient_b@example.com",
            "password": "TestPass123!",
        },
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Patient B must not access Patient A's prediction detail.
    detail = client.get(
        f"/predictions/history/{prediction.id}",
        headers=headers,
    )
    assert detail.status_code == 404, detail.text

    # Patient B must not download Patient A's report either.
    report = client.get(
        f"/predictions/history/{prediction.id}/report",
        headers=headers,
    )
    assert report.status_code == 404, report.text

def test_prediction_rejects_out_of_range_age(client):
    client.post("/auth/register", json={
        "email": "bounds_patient@example.com",
        "password": "TestPass123!",
        "full_name": "Bounds Patient",
        "role": "patient",
    })

    login_response = client.post("/auth/login", json={
        "email": "bounds_patient@example.com",
        "password": "TestPass123!",
    })
    assert login_response.status_code == 200, login_response.text

    token = login_response.json()["access_token"]

    response = client.post(
        "/predictions/heart_disease",
        headers={"Authorization": f"Bearer {token}"},
        json={"features": {
            "age": 100,  # Maximum allowed is 77
            "sex": 1,
            "cp": 3,
            "trestbps": 130,
            "chol": 250,
            "fbs": 0,
            "restecg": 0,
            "thalach": 150,
            "exang": 0,
            "oldpeak": 1.5,
            "slope": 1,
            "ca": 0,
            "thal": 3,
        }},
    )

    assert response.status_code == 422, response.text


def test_prediction_rejects_missing_required_feature(client):
    client.post("/auth/register", json={
        "email": "missing_feature@example.com",
        "password": "TestPass123!",
        "full_name": "Missing Feature Patient",
        "role": "patient",
    })

    login_response = client.post("/auth/login", json={
        "email": "missing_feature@example.com",
        "password": "TestPass123!",
    })
    assert login_response.status_code == 200, login_response.text
    token = login_response.json()["access_token"]

    features = {
        # "age" is intentionally omitted
        "sex": 1,
        "cp": 3,
        "trestbps": 130,
        "chol": 250,
        "fbs": 0,
        "restecg": 0,
        "thalach": 150,
        "exang": 0,
        "oldpeak": 1.5,
        "slope": 1,
        "ca": 0,
        "thal": 3,
    }

    response = client.post(
        "/predictions/heart_disease",
        headers={"Authorization": f"Bearer {token}"},
        json={"features": features},
    )

    assert response.status_code == 422, response.text
    assert "Missing required features" in response.text


def test_prediction_rejects_null_required_feature(client):
    client.post("/auth/register", json={
        "email": "null_feature@example.com",
        "password": "TestPass123!",
        "full_name": "Null Feature Patient",
        "role": "patient",
    })

    login_response = client.post("/auth/login", json={
        "email": "null_feature@example.com",
        "password": "TestPass123!",
    })
    assert login_response.status_code == 200, login_response.text
    token = login_response.json()["access_token"]

    response = client.post(
        "/predictions/heart_disease",
        headers={"Authorization": f"Bearer {token}"},
        json={"features": {
            "age": None,
            "sex": 1,
            "cp": 3,
            "trestbps": 130,
            "chol": 250,
            "fbs": 0,
            "restecg": 0,
            "thalach": 150,
            "exang": 0,
            "oldpeak": 1.5,
            "slope": 1,
            "ca": 0,
            "thal": 3,
        }},
    )

    assert response.status_code == 422, response.text
