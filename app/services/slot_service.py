from flask import request

from app.errors import NotFoundError, ForbiddenError, ConflictError
from app.extensions import db
from app.models.doctor import Doctor
from app.models.slot import Slot
from app.models.user import User


def create_slot(doctor: Doctor, data: dict) -> Slot:
    slot = Slot(
        doctor_id=doctor.id,
        start_time=data["start_time"],
        end_time=data["end_time"],
        is_available=True,
    )
    db.session.add(slot)
    db.session.commit()
    return slot


def list_slots_query():
    query = Slot.query
    doctor_id = request.args.get("doctor_id")
    if doctor_id:
        query = query.filter(Slot.doctor_id == int(doctor_id))
    is_available = request.args.get("is_available")
    if is_available is not None:
        query = query.filter(Slot.is_available == (is_available.lower() in ("1", "true", "yes")))
    date_str = request.args.get("date")
    if date_str:
        query = query.filter(db.func.date(Slot.start_time) == date_str)
    return query


def get_slot_or_404(slot_id: int) -> Slot:
    slot = db.session.get(Slot, slot_id)
    if slot is None:
        raise NotFoundError("slot", slot_id)
    return slot


def ensure_owner_doctor(slot: Slot, current_user: User) -> None:
    is_owner = current_user.doctor_profile is not None and current_user.doctor_profile.id == slot.doctor_id
    if not is_owner and current_user.role.value != "admin":
        raise ForbiddenError("Vous ne pouvez gérer que vos propres créneaux.")


def update_slot(slot: Slot, data: dict) -> Slot:
    if slot.appointment is not None and ("start_time" in data or "end_time" in data):
        raise ConflictError(
            code="SLOT_ALREADY_BOOKED",
            message="Ce créneau est déjà réservé, il ne peut plus être modifié.",
        )
    for key, value in data.items():
        setattr(slot, key, value)
    db.session.commit()
    return slot


def delete_slot(slot: Slot) -> None:
    if slot.appointment is not None:
        raise ConflictError(
            code="SLOT_ALREADY_BOOKED",
            message="Ce créneau est déjà réservé et ne peut pas être supprimé.",
        )
    db.session.delete(slot)
    db.session.commit()
