from flask import Blueprint, request, jsonify

from app.schemas.appointment_schema import AppointmentSchema, AppointmentCreateSchema
from app.services import appointment_service, auth_service
from app.utils.decorators import role_required
from app.utils.pagination import paginate_query

appointment_bp = Blueprint("appointments", __name__)

appointment_schema = AppointmentSchema()
appointment_create_schema = AppointmentCreateSchema()


@appointment_bp.post("")
@role_required("patient")
def create_appointment():
    """
    Réservation d'un créneau par le patient connecté.
    ---
    tags: [Appointments]
    """
    current_user = auth_service.get_current_user()
    payload = appointment_create_schema.load(request.get_json(force=True, silent=True) or {})
    appointment = appointment_service.book_appointment(current_user.patient_profile, payload)
    return jsonify(appointment_schema.dump(appointment)), 201


@appointment_bp.get("")
@role_required("patient", "doctor", "admin")
def list_appointments():
    """
    Liste des rendez-vous visibles par l'utilisateur connecté (patient: les siens,
    médecin: ceux de ses créneaux, admin: tous). Paginée, filtrable par statut.
    ---
    tags: [Appointments]
    """
    current_user = auth_service.get_current_user()
    query = appointment_service.list_appointments_query(current_user)
    query = query.order_by(appointment_service.Appointment.created_at.desc())
    items, meta = paginate_query(query)
    return jsonify({"data": AppointmentSchema(many=True).dump(items), "pagination": meta}), 200


@appointment_bp.get("/<int:appointment_id>")
@role_required("patient", "doctor", "admin")
def get_appointment(appointment_id):
    """
    Détail d'un rendez-vous (patient propriétaire, médecin du créneau, ou admin).
    ---
    tags: [Appointments]
    """
    current_user = auth_service.get_current_user()
    appointment = appointment_service.get_appointment_or_404(appointment_id)
    appointment_service.ensure_can_view(appointment, current_user)
    return jsonify(appointment_schema.dump(appointment)), 200


@appointment_bp.patch("/<int:appointment_id>/cancel")
@role_required("patient", "doctor", "admin")
def cancel_appointment(appointment_id):
    """
    Annulation d'un rendez-vous, possible jusqu'à 24h avant le créneau.
    ---
    tags: [Appointments]
    """
    current_user = auth_service.get_current_user()
    appointment = appointment_service.get_appointment_or_404(appointment_id)
    appointment = appointment_service.cancel_appointment(appointment, current_user)
    return jsonify(appointment_schema.dump(appointment)), 200
