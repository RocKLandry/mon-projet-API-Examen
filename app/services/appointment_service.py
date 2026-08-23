from datetime import datetime, timedelta, timezone

from flask import request

from app.errors import NotFoundError, ForbiddenError, ConflictError, UnprocessableError
from app.extensions import db
from app.models.appointment import Appointment, AppointmentStatus
from app.models.patient import Patient
from app.models.slot import Slot
from app.models.user import User

CANCELLATION_DEADLINE_HOURS = 24


def book_appointment(patient: Patient, data: dict) -> Appointment:
    slot = db.session.get(Slot, data["slot_id"])
    if slot is None:
        raise NotFoundError("slot", data["slot_id"])
    if not slot.is_available or slot.appointment is not None:
        raise ConflictError(
            code="SLOT_ALREADY_BOOKED",
            message="Ce créneau est déjà réservé.",
        )

    appointment = Appointment(
        patient_id=patient.id,
        slot_id=slot.id,
        reason=data.get("reason"),
        status=AppointmentStatus.CONFIRMED,
    )
    slot.is_available = False
    db.session.add(appointment)
    db.session.commit()
    return appointment


def list_appointments_query(current_user: User):
    query = Appointment.query.join(Slot)

    role = current_user.role.value
    if role == "patient":
        query = query.filter(Appointment.patient_id == current_user.patient_profile.id)
    elif role == "doctor":
        query = query.filter(Slot.doctor_id == current_user.doctor_profile.id)
    # admin: pas de filtre, voit tout

    status = request.args.get("status")
    if status:
        query = query.filter(Appointment.status == status)
    return query


def get_appointment_or_404(appointment_id: int) -> Appointment:
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        raise NotFoundError("appointment", appointment_id)
    return appointment


def ensure_can_view(appointment: Appointment, current_user: User) -> None:
    role = current_user.role.value
    if role == "admin":
        return
    if role == "patient" and current_user.patient_profile.id == appointment.patient_id:
        return
    if role == "doctor" and current_user.doctor_profile.id == appointment.slot.doctor_id:
        return
    # 404 plutôt que 403 pour ne pas confirmer l'existence de la ressource à un tiers
    raise NotFoundError("appointment", appointment.id)


def cancel_appointment(appointment: Appointment, current_user: User) -> Appointment:
    ensure_can_view(appointment, current_user)

    if appointment.status != AppointmentStatus.CONFIRMED:
        raise ConflictError(
            code="APPOINTMENT_NOT_CANCELLABLE",
            message="Ce rendez-vous n'est plus annulable (déjà annulé ou terminé).",
        )

    start_time = appointment.slot.start_time
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if start_time - now < timedelta(hours=CANCELLATION_DEADLINE_HOURS):
        raise UnprocessableError(
            code="CANCELLATION_TOO_LATE",
            message=f"L'annulation n'est possible que jusqu'à {CANCELLATION_DEADLINE_HOURS}h avant le rendez-vous.",
        )

    appointment.status = AppointmentStatus.CANCELLED
    appointment.cancelled_at = now
    appointment.slot.is_available = True
    db.session.commit()
    return appointment
