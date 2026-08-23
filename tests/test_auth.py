def test_register_patient_success(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "password": "password123",
            "role": "patient",
            "name": "Alice",
            "date_of_birth": "1990-01-01",
        },
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["role"] == "patient"
    assert "access_token" in body and "refresh_token" in body


def test_register_doctor_requires_specialty(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": "doc@example.com", "password": "password123", "role": "doctor", "name": "Dr X"},
    )
    assert resp.status_code == 422
    body = resp.get_json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "specialty" in str(body["error"]["details"])


def test_register_duplicate_email_conflict(client, make_patient):
    make_patient(email="dup@example.com")
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@example.com",
            "password": "password123",
            "role": "patient",
            "name": "Bob",
            "date_of_birth": "1990-01-01",
        },
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "EMAIL_ALREADY_USED"


def test_login_success(client, make_patient):
    make_patient(email="login@example.com", password="password123")
    resp = client.post("/api/v1/auth/login", json={"email": "login@example.com", "password": "password123"})
    assert resp.status_code == 200
    assert "access_token" in resp.get_json()


def test_login_wrong_password_returns_401(client, make_patient):
    make_patient(email="login2@example.com", password="password123")
    resp = client.post("/api/v1/auth/login", json={"email": "login2@example.com", "password": "wrong"})
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_me_requires_token(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_me_returns_profile(client, make_patient, auth_header):
    _, token = make_patient(email="me@example.com")
    resp = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["email"] == "me@example.com"
    assert body["profile"]["name"] == "Alice Martin"


def test_refresh_token_flow(client, make_patient):
    data = client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "password123",
            "role": "patient",
            "name": "Carl",
            "date_of_birth": "1985-06-01",
        },
    ).get_json()
    refresh_token = data["refresh_token"]
    resp = client.post("/api/v1/auth/refresh", headers={"Authorization": f"Bearer {refresh_token}"})
    assert resp.status_code == 200
    assert "access_token" in resp.get_json()
