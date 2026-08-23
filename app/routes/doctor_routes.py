from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.schemas.doctor_schema import DoctorSchema, DoctorUpdateSchema
from app.schemas.slot_schema import SlotSchema
from app.services import doctor_service, slot_service, auth_service
from app.utils.pagination import paginate_query, apply_sort
from app.models.doctor import Doctor
from app.models.slot import Slot

doctor_bp = Blueprint("doctors", __name__)

doctor_schema = DoctorSchema()
doctor_update_schema = DoctorUpdateSchema()
slot_schema = SlotSchema(many=True)


@doctor_bp.get("")
def list_doctors():
    """
    Liste publique des médecins, paginée, filtrable par spécialité, triable.
    ---
    tags: [Doctors]
    parameters:
      - name: specialty
        in: query
        type: string
      - name: page
        in: query
        type: integer
      - name: per_page
        in: query
        type: integer
      - name: sort
        in: query
        type: string
        description: "ex: name ou -name"
    """
    query = apply_sort(doctor_service.list_doctors_query(), Doctor, default_field="name")
    items, meta = paginate_query(query)
    return jsonify({"data": DoctorSchema(many=True).dump(items), "pagination": meta}), 200


@doctor_bp.get("/<int:doctor_id>")
def get_doctor(doctor_id):
    """
    Profil public d'un médecin.
    ---
    tags: [Doctors]
    """
    doctor = doctor_service.get_doctor_or_404(doctor_id)
    return jsonify(doctor_schema.dump(doctor)), 200


@doctor_bp.patch("/<int:doctor_id>")
@jwt_required()
def update_doctor(doctor_id):
    """
    Mise à jour du profil d'un médecin (le médecin lui-même, ou un admin).
    ---
    tags: [Doctors]
    """
    doctor = doctor_service.get_doctor_or_404(doctor_id)
    current_user = auth_service.get_current_user()
    doctor_service.ensure_owner_or_admin(doctor, current_user)
    payload = doctor_update_schema.load(request.get_json(force=True, silent=True) or {}, partial=True)
    doctor = doctor_service.update_doctor(doctor, payload)
    return jsonify(doctor_schema.dump(doctor)), 200


@doctor_bp.get("/<int:doctor_id>/slots")
def get_doctor_slots(doctor_id):
    """
    Disponibilités (créneaux) d'un médecin.
    ---
    tags: [Doctors]
    """
    doctor_service.get_doctor_or_404(doctor_id)
    query = Slot.query.filter(Slot.doctor_id == doctor_id)
    is_available = request.args.get("is_available")
    if is_available is not None:
        query = query.filter(Slot.is_available == (is_available.lower() in ("1", "true", "yes")))
    query = apply_sort(query, Slot, default_field="start_time")
    items, meta = paginate_query(query)
    return jsonify({"data": slot_schema.dump(items), "pagination": meta}), 200
