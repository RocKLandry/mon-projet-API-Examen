from marshmallow import Schema, fields, validate


class PatientSchema(Schema):
    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    email = fields.Email(dump_only=True)
    date_of_birth = fields.Date(dump_only=True)


class PatientUpdateSchema(Schema):
    name = fields.String(required=False, validate=validate.Length(min=1, max=255))
    email = fields.Email(required=False)
    date_of_birth = fields.Date(required=False)
