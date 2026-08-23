def test_get_my_profile(client, make_patient, auth_header):
    _, token = make_patient()
    resp = client.get("/api/v1/patients/me", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Alice Martin"


def test_get_my_profile_requires_patient_role(client, make_doctor, auth_header):
    _, token = make_doctor()
    resp = client.get("/api/v1/patients/me", headers=auth_header(token))
    assert resp.status_code == 403


def test_update_my_profile(client, make_patient, auth_header):
    _, token = make_patient()
    resp = client.patch("/api/v1/patients/me", json={"name": "Alice Dupont"}, headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Alice Dupont"


def test_my_appointments_empty_by_default(client, make_patient, auth_header):
    _, token = make_patient()
    resp = client.get("/api/v1/patients/me/appointments", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.get_json()["pagination"]["total_items"] == 0


def test_get_patient_by_id_requires_admin(client, make_patient, make_admin, auth_header):
    user, token = make_patient()
    _, admin_token = make_admin()
    patient_id = user["profile"]["id"]

    forbidden = client.get(f"/api/v1/patients/{patient_id}", headers=auth_header(token))
    assert forbidden.status_code == 403

    allowed = client.get(f"/api/v1/patients/{patient_id}", headers=auth_header(admin_token))
    assert allowed.status_code == 200
