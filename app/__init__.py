import logging
import time

from flask import Flask, jsonify, request

from app.config import get_config
from app.extensions import db, migrate, jwt, ma, cors, limiter
from app.errors import register_error_handlers
from app.routes import register_blueprints


def create_app(env_name: str | None = None, config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(get_config(env_name))
    if config_overrides:
        app.config.update(config_overrides)

    _init_extensions(app)
    register_error_handlers(app)
    register_blueprints(app)
    _configure_jwt_error_handlers(app)
    _configure_logging(app)
    _configure_security_headers(app)
    if app.config.get("SWAGGER_ENABLED"):
        _configure_swagger(app)

    return app


def _init_extensions(app: Flask) -> None:
    db.init_app(app)
    with app.app_context():
        from app import models  # noqa: F401  (enregistre les modèles auprès de SQLAlchemy)
    migrate.init_app(app, db)
    jwt.init_app(app)
    ma.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    limiter.init_app(app)


def _configure_jwt_error_handlers(app: Flask) -> None:
    @app.get("/")
    def index():
        return jsonify({"service": "API de téléconsultation", "version": "v1", "docs": "/docs/"})

    from app.extensions import jwt as jwt_manager

    def _error_body(code, message, status, details=None):
        return jsonify({"error": {"code": code, "message": message, "status": status, "details": details or {}}}), status

    @jwt_manager.unauthorized_loader
    def missing_token_callback(reason):
        return _error_body("UNAUTHORIZED", "Jeton d'authentification manquant.", 401)

    @jwt_manager.invalid_token_loader
    def invalid_token_callback(reason):
        return _error_body("INVALID_TOKEN", "Jeton d'authentification invalide.", 401)

    @jwt_manager.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return _error_body("TOKEN_EXPIRED", "Le jeton a expiré.", 401)

    @jwt_manager.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return _error_body("TOKEN_REVOKED", "Le jeton a été révoqué.", 401)


def _configure_logging(app: Flask) -> None:
    if not app.logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s in %(module)s: %(message)s"))
        app.logger.addHandler(handler)
    app.logger.setLevel(logging.DEBUG if app.config.get("DEBUG") else logging.INFO)

    @app.before_request
    def _start_timer():
        request._start_time = time.monotonic()

    @app.after_request
    def _log_request(response):
        duration_ms = None
        if hasattr(request, "_start_time"):
            duration_ms = round((time.monotonic() - request._start_time) * 1000, 2)
        app.logger.info(
            "%s %s -> %s (%sms)", request.method, request.path, response.status_code, duration_ms
        )
        return response


def _configure_security_headers(app: Flask) -> None:
    @app.after_request
    def _set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Cache-Control", "no-store")
        return response


def _configure_swagger(app: Flask) -> None:
    from flasgger import Swagger

    template = {
        "info": {
            "title": "API de téléconsultation",
            "description": "Projet final — Sujet D (Conception d'API REST avec Flask)",
            "version": "1.0.0",
        },
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "Format: **Bearer &lt;token&gt;**",
            }
        },
    }
    app.config["SWAGGER"] = {
        "title": "API de téléconsultation",
        "uiversion": 3,
        "specs_route": "/docs/",
    }
    Swagger(app, template=template)
