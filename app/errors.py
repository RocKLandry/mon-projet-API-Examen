"""Gestion des erreurs : exception métier unique + gestionnaire global JSON.

Toute erreur renvoyée par l'API (attendue ou non) prend la forme :
    {"error": {"code": str, "message": str, "status": int, "details": dict}}
"""
from flask import jsonify
from werkzeug.exceptions import HTTPException
from marshmallow import ValidationError


class ApiError(Exception):
    """Exception métier levée volontairement par les services/routes.

    `code` est un identifiant stable (SCREAMING_SNAKE_CASE) exploitable par un
    client. `status` est le code HTTP correspondant.
    """

    def __init__(self, code: str, message: str, status: int = 400, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}

    def to_response(self):
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "status": self.status,
                "details": self.details,
            }
        }, self.status


# --- Raccourcis pour les cas les plus fréquents (voir docs/CONCEPTION.md, Q3) ---

class NotFoundError(ApiError):
    def __init__(self, resource: str, resource_id=None):
        message = f"{resource} introuvable."
        if resource_id is not None:
            message = f"{resource} {resource_id!r} introuvable."
        super().__init__(code=f"{resource.upper()}_NOT_FOUND", message=message, status=404)


class ConflictError(ApiError):
    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(code=code, message=message, status=409, details=details)


class UnprocessableError(ApiError):
    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(code=code, message=message, status=422, details=details)


class ForbiddenError(ApiError):
    def __init__(self, message: str = "Accès interdit."):
        super().__init__(code="FORBIDDEN", message=message, status=403)


class UnauthorizedError(ApiError):
    def __init__(self, message: str = "Authentification requise."):
        super().__init__(code="UNAUTHORIZED", message=message, status=401)


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        body, status = err.to_response()
        return jsonify(body), status

    @app.errorhandler(ValidationError)
    def handle_marshmallow_error(err: ValidationError):
        body = {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Les données envoyées sont invalides.",
                "status": 422,
                "details": err.messages,
            }
        }
        return jsonify(body), 422

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        body = {
            "error": {
                "code": err.name.upper().replace(" ", "_"),
                "message": err.description or err.name,
                "status": err.code,
                "details": {},
            }
        }
        return jsonify(body), err.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        app.logger.exception("Erreur non gérée: %s", err)
        body = {
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "Une erreur interne est survenue.",
                "status": 500,
                "details": {},
            }
        }
        return jsonify(body), 500
