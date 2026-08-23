"""Enregistrement centralisé des blueprints versionnés (/api/v1)."""
from app.routes.auth_routes import auth_bp
from app.routes.doctor_routes import doctor_bp
from app.routes.patient_routes import patient_bp
from app.routes.slot_routes import slot_bp
from app.routes.appointment_routes import appointment_bp
from app.routes.health_routes import health_bp

API_PREFIX = "/api/v1"


def register_blueprints(app):
    app.register_blueprint(auth_bp, url_prefix=f"{API_PREFIX}/auth")
    app.register_blueprint(doctor_bp, url_prefix=f"{API_PREFIX}/doctors")
    app.register_blueprint(patient_bp, url_prefix=f"{API_PREFIX}/patients")
    app.register_blueprint(slot_bp, url_prefix=f"{API_PREFIX}/slots")
    app.register_blueprint(appointment_bp, url_prefix=f"{API_PREFIX}/appointments")
    app.register_blueprint(health_bp)  # /health, sans préfixe de version
