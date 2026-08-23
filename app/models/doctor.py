from app.extensions import db


class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    specialty = db.Column(db.String(120), nullable=False, index=True)
    email = db.Column(db.String(255), nullable=False)

    user = db.relationship("User", back_populates="doctor_profile")

    # Volumineux et rarement nécessaire avec le profil -> lazy (voir Q5).
    slots = db.relationship(
        "Slot", back_populates="doctor", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Doctor {self.name} ({self.specialty})>"
