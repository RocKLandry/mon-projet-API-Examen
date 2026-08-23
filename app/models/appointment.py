import enum
from datetime import datetime, timezone

from app.extensions import db


class AppointmentStatus(str, enum.Enum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False, index=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("slots.id"), unique=True, nullable=False)
    reason = db.Column(db.String(500), nullable=True)
    status = db.Column(
        db.Enum(AppointmentStatus, name="appointment_status_enum"),
        nullable=False,
        default=AppointmentStatus.CONFIRMED,
    )
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    cancelled_at = db.Column(db.DateTime, nullable=True)

    # Toujours affichées ensemble sur /appointments -> eager (voir Q5, anti N+1).
    patient = db.relationship("Patient", back_populates="appointments", lazy="joined")
    slot = db.relationship("Slot", back_populates="appointment", lazy="joined")

    def __repr__(self):
        return f"<Appointment patient={self.patient_id} slot={self.slot_id} status={self.status}>"
