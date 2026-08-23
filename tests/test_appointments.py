from datetime import datetime, timedelta, timezone


def _create_slot(client, auth_header, token, payload):
    resp = client.post("/api/v1/slots", json=payload, headers=auth_header(token))
    assert resp.status_code == 201
    return resp.get_json()


def test_book_appointment_success(client, make_doctor, make_patient, auth_header, future_slot_payload):
    _, doc_token = make_doctor()
    _, pat_token = make_patient()
    slot = _create_slot(client, auth_header, doc_token, future_slot_payload())

    resp = client.post(
        "/api/v1/appointments",
        json={"slot_id": slot["id"], "reason": "Contrôle annuel"},
        headers=auth_header(pat_token),
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["status"] == "confirmed"
    assert body["slot"]["is_available"] is False


def test_book_already_booked_slot_returns_409(client, make_doctor, make_patient, auth_header, future_slot_payload):
    _, doc_token = make_doctor()
    _, pat_token1 = make_patient(email="p1@example.com")
    _, pat_token2 = make_patient(email="p2@example.com")
    slot = _create_slot(client, auth_header, doc_token, future_slot_payload())

    resp1 = client.post(
        "/api/v1/appointments", json={"slot_id": slot["id"]}, headers=auth_header(pat_token1)
    )
    assert resp1.status_code == 201

    resp2 = client.post(
        "/api/v1/appointments", json={"slot_id": slot["id"]}, headers=auth_header(pat_token2)
    )
    assert resp2.status_code == 409
    assert resp2.get_json()["error"]["code"] == "SLOT_ALREADY_BOOKED"


def test_book_requires_patient_role(client, make_doctor, auth_header, future_slot_payload):
    _, doc_token = make_doctor()
    slot = _create_slot(client, auth_header, doc_token, future_slot_payload())
    resp = client.post("/api/v1/appointments", json={"slot_id": slot["id"]}, headers=auth_header(doc_token))
    assert resp.status_code == 403


def test_patient_sees_only_own_appointments(client, make_doctor, make_patient, auth_header, future_slot_payload):
    _, doc_token = make_doctor()
    _, pat_token1 = make_patient(email="p1@example.com")
    _, pat_token2 = make_patient(email="p2@example.com")

    slot1 = _create_slot(client, auth_header, doc_token, future_slot_payload(days_ahead=3))
    client.post("/api/v1/appointments", json={"slot_id": slot1["id"]}, headers=auth_header(pat_token1))

    resp = client.get("/api/v1/appointments", headers=auth_header(pat_token2))
    assert resp.status_code == 200
    assert resp.get_json()["pagination"]["total_items"] == 0

    resp2 = client.get("/api/v1/appointments", headers=auth_header(pat_token1))
    assert resp2.get_json()["pagination"]["total_items"] == 1


def test_doctor_sees_appointments_for_own_slots(client, make_doctor, make_patient, auth_header, future_slot_payload):
    _, doc_token = make_doctor()
    _, pat_token = make_patient()
    slot = _create_slot(client, auth_header, doc_token, future_slot_payload())
    client.post("/api/v1/appointments", json={"slot_id": slot["id"]}, headers=auth_header(pat_token))

    resp = client.get("/api/v1/appointments", headers=auth_header(doc_token))
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["pagination"]["total_items"] == 1
    assert body["data"][0]["patient"]["name"] == "Alice Martin"


def test_get_appointment_not_owner_returns_404(client, make_doctor, make_patient, auth_header, future_slot_payload):
    _, doc_token = make_doctor()
    _, pat_token1 = make_patient(email="p1@example.com")
    _, pat_token2 = make_patient(email="p2@example.com")
    slot = _create_slot(client, auth_header, doc_token, future_slot_payload())
    created = client.post(
        "/api/v1/appointments", json={"slot_id": slot["id"]}, headers=auth_header(pat_token1)
    ).get_json()

    resp = client.get(f"/api/v1/appointments/{created['id']}", headers=auth_header(pat_token2))
    assert resp.status_code == 404


def test_cancel_appointment_success(client, make_doctor, make_patient, auth_header, future_slot_payload):
    _, doc_token = make_doctor()
    _, pat_token = make_patient()
    slot = _create_slot(client, auth_header, doc_token, future_slot_payload(days_ahead=5))
    created = client.post(
        "/api/v1/appointments", json={"slot_id": slot["id"]}, headers=auth_header(pat_token)
    ).get_json()

    resp = client.patch(f"/api/v1/appointments/{created['id']}/cancel", headers=auth_header(pat_token))
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "cancelled"

    # Le créneau redevient disponible
    slot_resp = client.get(f"/api/v1/slots/{slot['id']}")
    assert slot_resp.get_json()["is_available"] is True


def test_cancel_appointment_too_late_returns_422(client, make_doctor, make_patient, auth_header, db, app):
    _, doc_token = make_doctor()
    _, pat_token = make_patient()

    # Créneau dans 30 minutes (moins de 24h) créé directement en base pour
    # contourner la contrainte de délai minimal appliquée à la création.
    with app.app_context():
        from app.models.doctor import Doctor
        from app.models.slot import Slot

        doctor = Doctor.query.first()
        start = datetime.now(timezone.utc) + timedelta(minutes=30)
        slot = Slot(doctor_id=doctor.id, start_time=start, end_time=start + timedelta(minutes=20), is_available=True)
        db.session.add(slot)
        db.session.commit()
        slot_id = slot.id

    created = client.post(
        "/api/v1/appointments", json={"slot_id": slot_id}, headers=auth_header(pat_token)
    ).get_json()

    resp = client.patch(f"/api/v1/appointments/{created['id']}/cancel", headers=auth_header(pat_token))
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "CANCELLATION_TOO_LATE"


def test_cancel_appointment_forbidden_for_other_patient(
    client, make_doctor, make_patient, auth_header, future_slot_payload
):
    _, doc_token = make_doctor()
    _, pat_token1 = make_patient(email="p1@example.com")
    _, pat_token2 = make_patient(email="p2@example.com")
    slot = _create_slot(client, auth_header, doc_token, future_slot_payload())
    created = client.post(
        "/api/v1/appointments", json={"slot_id": slot["id"]}, headers=auth_header(pat_token1)
    ).get_json()

    resp = client.patch(f"/api/v1/appointments/{created['id']}/cancel", headers=auth_header(pat_token2))
    assert resp.status_code == 404
