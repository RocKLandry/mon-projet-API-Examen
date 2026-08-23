from flask import Blueprint, request, jsonify

from app.schemas.patient_schema import PatientSchema, PatientUpdateSchema
from app.schemas.appointment_schema import AppointmentSchema
from app.services import patient_service, auth_service
from app.utils.decorators import role_required
from app.utils.pagination import paginate_query
from app.models.appointment import Appointment

patient_bp = Blueprint("patients", __name__)

patient_schema = PatientSchema()
patient_update_schema = PatientUpdateSchema()
appointment_schema = AppointmentSchema(many=True)


@patient_bp.get("/me")
@role_required("patient")
def get_my_profile():
    """
    Profil du patient connecté.
    ---
    tags: [Patients]
    """
    current_user = auth_service.get_current_user()
    return jsonify(patient_schema.dump(current_user.patient_profile)), 200


@patient_bp.patch("/me")
@role_required("patient")
def update_my_profile():
    """
    Mise à jour du profil du patient connecté.
    ---
    tags: [Patients]
    """
    current_user = auth_service.get_current_user()
    payload = patient_update_schema.load(request.get_json(force=True, silent=True) or {}, partial=True)
    patient = patient_service.update_patient(current_user.patient_profile, payload)
    return jsonify(patient_schema.dump(patient)), 200


@patient_bp.get("/me/appointments")
@role_required("patient")
def get_my_appointments():
    """
    Historique des rendez-vous du patient connecté (paginé, filtrable par statut).
    ---
    tags: [Patients]
    """
    current_user = auth_service.get_current_user()
    query = patient_service.list_patient_appointments_query(current_user.patient_profile)
    status = request.args.get("status")
    if status:
        query = query.filter(Appointment.status == status)
    query = query.order_by(Appointment.created_at.desc())
    items, meta = paginate_query(query)
    return jsonify({"data": appointment_schema.dump(items), "pagination": meta}), 200


@patient_bp.get("/<int:patient_id>")
@role_required("admin")
def get_patient(patient_id):
    """
    Profil d'un patient (réservé à l'administration).
    ---
    tags: [Patients]
    """
    patient = patient_service.get_patient_or_404(patient_id)
    return jsonify(patient_schema.dump(patient)), 200
