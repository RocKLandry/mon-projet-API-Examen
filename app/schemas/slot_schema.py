from datetime import timedelta

from marshmallow import Schema, fields, validates_schema, ValidationError

MIN_DURATION_MIN = 15
MAX_DURATION_MIN = 120


def _validate_time_range(start_time, end_time):
    if start_time is None or end_time is None:
        return
    if start_time >= end_time:
        raise ValidationError({"end_time": ["end_time doit être postérieur à start_time."]})
    duration = (end_time - start_time) / timedelta(minutes=1)
    if not (MIN_DURATION_MIN <= duration <= MAX_DURATION_MIN):
        raise ValidationError(
            {"end_time": [f"la durée du créneau doit être comprise entre {MIN_DURATION_MIN} et {MAX_DURATION_MIN} minutes."]}
        )


class SlotSchema(Schema):
    id = fields.Integer(dump_only=True)
    doctor_id = fields.Integer(dump_only=True)
    start_time = fields.DateTime(required=True)
    end_time = fields.DateTime(required=True)
    is_available = fields.Boolean(dump_only=True)


class SlotCreateSchema(Schema):
    start_time = fields.DateTime(required=True)
    end_time = fields.DateTime(required=True)

    @validates_schema
    def validate_range(self, data, **kwargs):
        _validate_time_range(data.get("start_time"), data.get("end_time"))


class SlotUpdateSchema(Schema):
    start_time = fields.DateTime(required=False)
    end_time = fields.DateTime(required=False)
    is_available = fields.Boolean(required=False)

    @validates_schema
    def validate_range(self, data, **kwargs):
        if "start_time" in data and "end_time" in data:
            _validate_time_range(data.get("start_time"), data.get("end_time"))
