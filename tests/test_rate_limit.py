from app import create_app
from app.extensions import db as _db


def test_login_is_rate_limited():
    """Vérifie que /auth/login est protégée par une limitation de débit (durcissement)."""
    app = create_app("testing", config_overrides={"RATELIMIT_ENABLED": True})
    with app.app_context():
        _db.create_all()
        client = app.test_client()

        statuses = []
        for _ in range(7):
            resp = client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "wrong"})
            statuses.append(resp.status_code)

        _db.session.remove()
        _db.drop_all()

    assert 429 in statuses
    assert statuses.count(401) <= 5
