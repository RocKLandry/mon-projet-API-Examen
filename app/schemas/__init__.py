from app.schemas.auth_schema import RegisterSchema, LoginSchema, UserSchema
from app.schemas.doctor_schema import DoctorSchema, DoctorUpdateSchema
from app.schemas.patient_schema import PatientSchema, PatientUpdateSchema
from app.schemas.slot_schema import SlotSchema, SlotCreateSchema, SlotUpdateSchema
from app.schemas.appointment_schema import AppointmentSchema, AppointmentCreateSchema

__all__ = [
    "RegisterSchema",
    "LoginSchema",
    "UserSchema",
    "DoctorSchema",
    "DoctorUpdateSchema",
    "PatientSchema",
    "PatientUpdateSchema",
    "SlotSchema",
    "SlotCreateSchema",
    "SlotUpdateSchema",
    "AppointmentSchema",
    "AppointmentCreateSchema",
]
