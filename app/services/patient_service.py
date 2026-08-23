from app.errors import NotFoundError
from app.extensions import db
from app.models.patient import Patient


def get_patient_or_404(patient_id: int) -> Patient:
    patient = db.session.get(Patient, patient_id)
    if patient is None:
        raise NotFoundError("patient", patient_id)
    return patient


def update_patient(patient: Patient, data: dict) -> Patient:
    for key, value in data.items():
        setattr(patient, key, value)
    db.session.commit()
    return patient


def list_patient_appointments_query(patient: Patient):
    return patient.appointments
