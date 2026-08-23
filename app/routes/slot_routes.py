from flask import Blueprint, request, jsonify

from app.schemas.slot_schema import SlotSchema, SlotCreateSchema, SlotUpdateSchema
from app.services import slot_service, auth_service
from app.utils.decorators import role_required
from app.utils.pagination import paginate_query, apply_sort
from app.models.slot import Slot

slot_bp = Blueprint("slots", __name__)

slot_schema = SlotSchema()
slot_create_schema = SlotCreateSchema()
slot_update_schema = SlotUpdateSchema()


@slot_bp.post("")
@role_required("doctor")
def create_slot():
    """
    Création d'un créneau par le médecin connecté.
    ---
    tags: [Slots]
    """
    current_user = auth_service.get_current_user()
    payload = slot_create_schema.load(request.get_json(force=True, silent=True) or {})
    slot = slot_service.create_slot(current_user.doctor_profile, payload)
    return jsonify(slot_schema.dump(slot)), 201


@slot_bp.get("")
def list_slots():
    """
    Liste publique des créneaux, paginée, filtrable et triable.
    ---
    tags: [Slots]
    parameters:
      - name: doctor_id
        in: query
        type: integer
      - name: is_available
        in: query
        type: boolean
      - name: date
        in: query
        type: string
      - name: sort
        in: query
        type: string
    """
    query = apply_sort(slot_service.list_slots_query(), Slot, default_field="start_time")
    items, meta = paginate_query(query)
    return jsonify({"data": SlotSchema(many=True).dump(items), "pagination": meta}), 200


@slot_bp.get("/<int:slot_id>")
def get_slot(slot_id):
    """
    Détail d'un créneau.
    ---
    tags: [Slots]
    """
    slot = slot_service.get_slot_or_404(slot_id)
    return jsonify(slot_schema.dump(slot)), 200


@slot_bp.patch("/<int:slot_id>")
@role_required("doctor", "admin")
def update_slot(slot_id):
    """
    Mise à jour d'un créneau par son médecin propriétaire.
    ---
    tags: [Slots]
    """
    slot = slot_service.get_slot_or_404(slot_id)
    current_user = auth_service.get_current_user()
    slot_service.ensure_owner_doctor(slot, current_user)
    payload = slot_update_schema.load(request.get_json(force=True, silent=True) or {}, partial=True)
    slot = slot_service.update_slot(slot, payload)
    return jsonify(slot_schema.dump(slot)), 200


@slot_bp.delete("/<int:slot_id>")
@role_required("doctor", "admin")
def delete_slot(slot_id):
    """
    Suppression d'un créneau non réservé, par son médecin propriétaire.
    ---
    tags: [Slots]
    """
    slot = slot_service.get_slot_or_404(slot_id)
    current_user = auth_service.get_current_user()
    slot_service.ensure_owner_doctor(slot, current_user)
    slot_service.delete_slot(slot)
    return "", 204
