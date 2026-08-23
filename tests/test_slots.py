def test_create_slot_requires_doctor_role(client, make_patient, auth_header, future_slot_payload):
    _, token = make_patient()
    resp = client.post("/api/v1/slots", json=future_slot_payload(), headers=auth_header(token))
    assert resp.status_code == 403


def test_create_slot_success(client, make_doctor, auth_header, future_slot_payload):
    _, token = make_doctor()
    resp = client.post("/api/v1/slots", json=future_slot_payload(), headers=auth_header(token))
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["is_available"] is True


def test_create_slot_invalid_order_returns_422(client, make_doctor, auth_header):
    _, token = make_doctor()
    resp = client.post(
        "/api/v1/slots",
        json={"start_time": "2026-09-01T10:00:00", "end_time": "2026-09-01T09:00:00"},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


def test_create_slot_duration_too_short_returns_422(client, make_doctor, auth_header):
    _, token = make_doctor()
    resp = client.post(
        "/api/v1/slots",
        json={"start_time": "2026-09-01T10:00:00", "end_time": "2026-09-01T10:05:00"},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


def test_create_slot_duration_too_long_returns_422(client, make_doctor, auth_header):
    _, token = make_doctor()
    resp = client.post(
        "/api/v1/slots",
        json={"start_time": "2026-09-01T10:00:00", "end_time": "2026-09-01T13:00:00"},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


def test_list_and_filter_slots(client, make_doctor, auth_header, future_slot_payload):
    _, token = make_doctor()
    client.post("/api/v1/slots", json=future_slot_payload(), headers=auth_header(token))
    resp = client.get("/api/v1/slots?is_available=true")
    assert resp.status_code == 200
    assert resp.get_json()["pagination"]["total_items"] == 1


def test_delete_slot_by_owner(client, make_doctor, auth_header, future_slot_payload):
    _, token = make_doctor()
    created = client.post("/api/v1/slots", json=future_slot_payload(), headers=auth_header(token)).get_json()
    resp = client.delete(f"/api/v1/slots/{created['id']}", headers=auth_header(token))
    assert resp.status_code == 204


def test_delete_slot_forbidden_for_other_doctor(client, make_doctor, auth_header, future_slot_payload):
    _, token1 = make_doctor(email="owner@example.com")
    _, token2 = make_doctor(email="other@example.com")
    created = client.post("/api/v1/slots", json=future_slot_payload(), headers=auth_header(token1)).get_json()
    resp = client.delete(f"/api/v1/slots/{created['id']}", headers=auth_header(token2))
    assert resp.status_code == 403


def test_get_slot_not_found(client):
    resp = client.get("/api/v1/slots/999")
    assert resp.status_code == 404
