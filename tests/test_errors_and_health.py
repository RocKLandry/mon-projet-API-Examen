def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_404_route_is_json(client):
    resp = client.get("/api/v1/unknown-route")
    assert resp.status_code == 404
    assert resp.get_json()["error"]["status"] == 404


def test_protected_route_without_token_returns_401_json(client):
    resp = client.get("/api/v1/patients/me")
    assert resp.status_code == 401
    body = resp.get_json()
    assert body["error"]["code"] == "UNAUTHORIZED"


def test_protected_route_with_invalid_token_returns_401(client):
    resp = client.get("/api/v1/patients/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_register_missing_fields_returns_422(client):
    resp = client.post("/api/v1/auth/register", json={"email": "bad-email"})
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_index_route(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "docs" in resp.get_json()
