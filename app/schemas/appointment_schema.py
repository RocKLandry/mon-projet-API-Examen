from marshmallow import Schema, fields, validate

from app.schemas.patient_schema import PatientSchema
from app.schemas.slot_schema import SlotSchema


class AppointmentSchema(Schema):
    id = fields.Integer(dump_only=True)
    patient = fields.Nested(PatientSchema, dump_only=True)
    slot = fields.Nested(SlotSchema, dump_only=True)
    reason = fields.String(dump_only=True)
    status = fields.Method("get_status", dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    cancelled_at = fields.DateTime(dump_only=True, allow_none=True)
    overdue = fields.Method("get_overdue", dump_only=True)

    def get_status(self, obj):
        return obj.status.value if hasattr(obj.status, "value") else obj.status

    def get_overdue(self, obj):
        """True si le créneau du rdv est passé et que le rdv n'a jamais eu lieu."""
        from datetime import datetime, timezone

        if obj.status.value != "confirmed":
            return False
        end_time = obj.slot.end_time
        if end_time.tzinfo is None:
            end_time = end_time.replace(tzinfo=timezone.utc)
        return end_time < datetime.now(timezone.utc)


class AppointmentCreateSchema(Schema):
    slot_id = fields.Integer(required=True)
    reason = fields.String(required=False, validate=validate.Length(max=500), allow_none=True)
