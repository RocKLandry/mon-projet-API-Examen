from flask import request

from app.errors import NotFoundError, ForbiddenError
from app.extensions import db
from app.models.doctor import Doctor
from app.models.user import User


def list_doctors_query():
    query = Doctor.query
    specialty = request.args.get("specialty")
    if specialty:
        query = query.filter(Doctor.specialty.ilike(f"%{specialty}%"))
    return query


def get_doctor_or_404(doctor_id: int) -> Doctor:
    doctor = db.session.get(Doctor, doctor_id)
    if doctor is None:
        raise NotFoundError("doctor", doctor_id)
    return doctor


def ensure_owner_or_admin(doctor: Doctor, current_user: User) -> None:
    is_owner = current_user.doctor_profile is not None and current_user.doctor_profile.id == doctor.id
    if not is_owner and current_user.role.value != "admin":
        raise ForbiddenError("Vous ne pouvez modifier que votre propre profil.")


def update_doctor(doctor: Doctor, data: dict) -> Doctor:
    for key, value in data.items():
        setattr(doctor, key, value)
    db.session.commit()
    return doctor
