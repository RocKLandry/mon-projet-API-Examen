from app.extensions import db


class Slot(db.Model):
    __tablename__ = "slots"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False, index=True)
    start_time = db.Column(db.DateTime, nullable=False, index=True)
    end_time = db.Column(db.DateTime, nullable=False)
    is_available = db.Column(db.Boolean, nullable=False, default=True)

    doctor = db.relationship("Doctor", back_populates="slots")

    # Un créneau n'a au plus qu'un seul rendez-vous : la contrainte UNIQUE est posée
    # côté Appointment.slot_id (voir models/appointment.py) et matérialise en base la
    # règle "un créneau déjà réservé ne peut pas l'être une seconde fois".
    appointment = db.relationship(
        "Appointment", back_populates="slot", uselist=False, lazy="joined"
    )

    __table_args__ = (
        db.CheckConstraint("end_time > start_time", name="ck_slot_end_after_start"),
    )

    def __repr__(self):
        return f"<Slot doctor={self.doctor_id} {self.start_time}-{self.end_time}>"
