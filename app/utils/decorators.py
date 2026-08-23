"""Décorateurs de contrôle d'accès par rôle, au-dessus de flask-jwt-extended."""
from functools import wraps

from flask_jwt_extended import verify_jwt_in_request, get_jwt

from app.errors import ForbiddenError


def role_required(*roles):
    """Exige un JWT valide ET un claim `role` parmi `roles`.

    Usage: @role_required("doctor", "admin")
    """

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get("role") not in roles:
                raise ForbiddenError(
                    f"Cette action nécessite l'un des rôles suivants : {', '.join(roles)}."
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def jwt_required_json(fn):
    """Simple alias explicite : exige un JWT valide, sans contrainte de rôle."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        return fn(*args, **kwargs)

    return wrapper
