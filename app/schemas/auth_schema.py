from marshmallow import Schema, fields, validate, validates_schema, ValidationError

ROLES_REGISTRABLE = ("patient", "doctor")


class RegisterSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True, validate=validate.Length(min=8))
    role = fields.String(required=True, validate=validate.OneOf(ROLES_REGISTRABLE))
    name = fields.String(required=True, validate=validate.Length(min=1, max=255))

    # Spécifique patient
    date_of_birth = fields.Date(required=False)

    # Spécifique médecin
    specialty = fields.String(required=False, validate=validate.Length(min=1, max=120))

    @validates_schema
    def validate_role_specific_fields(self, data, **kwargs):
        role = data.get("role")
        if role == "patient" and not data.get("date_of_birth"):
            raise ValidationError({"date_of_birth": ["requis pour un patient."]})
        if role == "doctor" and not data.get("specialty"):
            raise ValidationError({"specialty": ["requis pour un médecin."]})


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True)


class UserSchema(Schema):
    id = fields.Integer(dump_only=True)
    email = fields.Email(dump_only=True)
    role = fields.Method("get_role", dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    profile = fields.Method("get_profile", dump_only=True)

    def get_role(self, obj):
        return obj.role.value if hasattr(obj.role, "value") else obj.role

    def get_profile(self, obj):
        from app.schemas.doctor_schema import DoctorSchema
        from app.schemas.patient_schema import PatientSchema

        if obj.doctor_profile is not None:
            return DoctorSchema().dump(obj.doctor_profile)
        if obj.patient_profile is not None:
            return PatientSchema().dump(obj.patient_profile)
        return None
