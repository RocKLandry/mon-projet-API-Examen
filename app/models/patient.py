from app.extensions import db


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)

    user = db.relationship("User", back_populates="patient_profile")

    # Historique paginé/filtré -> lazy dynamic (voir Q5).
    appointments = db.relationship(
        "Appointment", back_populates="patient", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Patient {self.name}>"
