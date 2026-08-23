from marshmallow import Schema, fields, validate


class DoctorSchema(Schema):
    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    specialty = fields.String(dump_only=True)
    email = fields.Email(dump_only=True)


class DoctorUpdateSchema(Schema):
    name = fields.String(required=False, validate=validate.Length(min=1, max=255))
    specialty = fields.String(required=False, validate=validate.Length(min=1, max=120))
    email = fields.Email(required=False)
