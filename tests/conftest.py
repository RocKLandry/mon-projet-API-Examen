import os
from datetime import datetime, timedelta, timezone

import pytest

os.environ["FLASK_ENV"] = "testing"

from app import create_app
from app.extensions import db as _db
from app.models.user import User, Role
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.slot import Slot


@pytest.fixture()
def app():
    application = create_app("testing")
    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db(app):
    return _db


def _register(client, email, password, role, **extra):
    payload = {"email": email, "password": password, "role": role, **extra}
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()


@pytest.fixture()
def make_doctor(client, db):
    """Crée un médecin (User+Doctor) et retourne (doctor, access_token)."""

    def _make(email="doc@example.com", password="password123", name="Dr House", specialty="Cardiologie"):
        data = _register(client, email, password, "doctor", name=name, specialty=specialty)
        return data["user"], data["access_token"]

    return _make


@pytest.fixture()
def make_patient(client, db):
    """Crée un patient (User+Patient) et retourne (user, access_token)."""

    def _make(email="pat@example.com", password="password123", name="Alice Martin", date_of_birth="1990-05-12"):
        data = _register(
            client, email, password, "patient", name=name, date_of_birth=date_of_birth
        )
        return data["user"], data["access_token"]

    return _make


@pytest.fixture()
def make_admin(app, db):
    """Crée directement un admin en base (pas de route d'inscription admin)."""

    def _make(email="admin@example.com", password="password123"):
        with app.app_context():
            user = User(email=email, role=Role.ADMIN)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            user_id = user.id
        from app.services.auth_service import issue_tokens, get_user_or_404

        with app.app_context():
            user = get_user_or_404(user_id)
            tokens = issue_tokens(user)
        return user_id, tokens["access_token"]

    return _make


@pytest.fixture()
def auth_header():
    def _header(token):
        return {"Authorization": f"Bearer {token}"}

    return _header


@pytest.fixture()
def future_slot_payload():
    """Créneau valide, largement dans le futur (>24h), durée 30 min."""

    def _payload(days_ahead=3, duration_minutes=30):
        start = datetime.now(timezone.utc) + timedelta(days=days_ahead)
        end = start + timedelta(minutes=duration_minutes)
        return {
            "start_time": start.replace(microsecond=0).isoformat(),
            "end_time": end.replace(microsecond=0).isoformat(),
        }

    return _payload
