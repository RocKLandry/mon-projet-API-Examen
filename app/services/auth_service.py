"""Logique métier de l'authentification. Aucune requête HTTP ici : uniquement
des fonctions Python pures / ORM, testables indépendamment des routes."""
from flask_jwt_extended import create_access_token, create_refresh_token

from app.extensions import db
from app.errors import ApiError, UnauthorizedError
from app.models.user import User, Role
from app.models.doctor import Doctor
from app.models.patient import Patient


def register_user(data: dict) -> User:
    if User.query.filter_by(email=data["email"]).first() is not None:
        raise ApiError(code="EMAIL_ALREADY_USED", message="Cet email est déjà utilisé.", status=409)

    role = Role(data["role"])
    user = User(email=data["email"], role=role)
    user.set_password(data["password"])
    db.session.add(user)
    db.session.flush()  # obtient user.id sans committer

    if role == Role.PATIENT:
        profile = Patient(
            user_id=user.id,
            name=data["name"],
            email=data["email"],
            date_of_birth=data["date_of_birth"],
        )
    else:
        profile = Doctor(
            user_id=user.id,
            name=data["name"],
            email=data["email"],
            specialty=data["specialty"],
        )
    db.session.add(profile)
    db.session.commit()
    return user


def authenticate(email: str, password: str) -> User:
    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        raise UnauthorizedError("Email ou mot de passe incorrect.")
    return user


def issue_tokens(user: User) -> dict:
    additional_claims = {"role": user.role.value}
    access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)
    refresh_token = create_refresh_token(identity=str(user.id), additional_claims=additional_claims)
    return {"access_token": access_token, "refresh_token": refresh_token}


def get_user_or_404(user_id: int) -> User:
    from app.errors import NotFoundError

    user = db.session.get(User, user_id)
    if user is None:
        raise NotFoundError("user", user_id)
    return user


def get_current_user() -> User:
    """Récupère l'utilisateur authentifié à partir du JWT courant.

    Doit être appelée dans une route protégée par @jwt_required / role_required
    (le contexte de requête JWT doit déjà être vérifié).
    """
    from flask_jwt_extended import get_jwt_identity

    user_id = int(get_jwt_identity())
    return get_user_or_404(user_id)
