def test_list_doctors_public(client, make_doctor):
    make_doctor(email="d1@example.com", specialty="Cardiologie")
    make_doctor(email="d2@example.com", specialty="Dermatologie")
    resp = client.get("/api/v1/doctors")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["pagination"]["total_items"] == 2
    assert len(body["data"]) == 2


def test_list_doctors_filter_by_specialty(client, make_doctor):
    make_doctor(email="d1@example.com", specialty="Cardiologie")
    make_doctor(email="d2@example.com", specialty="Dermatologie")
    resp = client.get("/api/v1/doctors?specialty=Cardio")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["pagination"]["total_items"] == 1
    assert body["data"][0]["specialty"] == "Cardiologie"


def test_get_doctor_not_found(client):
    resp = client.get("/api/v1/doctors/999")
    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "DOCTOR_NOT_FOUND"


def test_update_doctor_requires_ownership(client, make_doctor, auth_header):
    doc1, token1 = make_doctor(email="owner@example.com")
    doc2, token2 = make_doctor(email="intruder@example.com")
    doctor_id = doc1["profile"]["id"]

    resp = client.patch(
        f"/api/v1/doctors/{doctor_id}",
        json={"specialty": "Neurologie"},
        headers=auth_header(token2),
    )
    assert resp.status_code == 403


def test_update_doctor_by_owner_succeeds(client, make_doctor, auth_header):
    doc1, token1 = make_doctor(email="owner2@example.com")
    doctor_id = doc1["profile"]["id"]
    resp = client.patch(
        f"/api/v1/doctors/{doctor_id}",
        json={"specialty": "Neurologie"},
        headers=auth_header(token1),
    )
    assert resp.status_code == 200
    assert resp.get_json()["specialty"] == "Neurologie"


def test_get_doctor_slots(client, make_doctor, auth_header, future_slot_payload):
    doc, token = make_doctor(email="slots@example.com")
    doctor_id = doc["profile"]["id"]
    client.post("/api/v1/slots", json=future_slot_payload(), headers=auth_header(token))
    resp = client.get(f"/api/v1/doctors/{doctor_id}/slots")
    assert resp.status_code == 200
    assert resp.get_json()["pagination"]["total_items"] == 1
