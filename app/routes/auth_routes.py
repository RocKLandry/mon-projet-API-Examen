from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity,
    create_access_token,
    get_jwt,
)

from app.extensions import limiter
from app.schemas.auth_schema import RegisterSchema, LoginSchema, UserSchema
from app.services import auth_service

auth_bp = Blueprint("auth", __name__)

register_schema = RegisterSchema()
login_schema = LoginSchema()
user_schema = UserSchema()


def _login_rate_limit() -> str:
    return current_app.config["LOGIN_RATE_LIMIT"]


@auth_bp.post("/register")
def register():
    """
    Inscription d'un patient ou d'un médecin.
    ---
    tags: [Auth]
    """
    payload = register_schema.load(request.get_json(force=True, silent=True) or {})
    user = auth_service.register_user(payload)
    tokens = auth_service.issue_tokens(user)
    return jsonify({"user": user_schema.dump(user), **tokens}), 201


@auth_bp.post("/login")
@limiter.limit(_login_rate_limit)
def login():
    """
    Connexion — retourne un jeton d'accès et un jeton de rafraîchissement.
    ---
    tags: [Auth]
    """
    payload = login_schema.load(request.get_json(force=True, silent=True) or {})
    user = auth_service.authenticate(payload["email"], payload["password"])
    tokens = auth_service.issue_tokens(user)
    return jsonify({"user": user_schema.dump(user), **tokens}), 200


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    """
    Génère un nouveau jeton d'accès à partir du jeton de rafraîchissement.
    ---
    tags: [Auth]
    """
    identity = get_jwt_identity()
    role = get_jwt().get("role")
    new_access_token = create_access_token(identity=identity, additional_claims={"role": role})
    return jsonify({"access_token": new_access_token}), 200


@auth_bp.get("/me")
@jwt_required()
def me():
    """
    Retourne l'utilisateur connecté et son profil (médecin ou patient).
    ---
    tags: [Auth]
    """
    user_id = int(get_jwt_identity())
    user = auth_service.get_user_or_404(user_id)
    return jsonify(user_schema.dump(user)), 200
