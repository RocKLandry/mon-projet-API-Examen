from flask import Blueprint, jsonify
from sqlalchemy import text

from app.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    """
    Vérifie que l'API répond ET que la base de données est joignable.
    ---
    tags: [Health]
    """
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "ok"
        status_code = 200
    except Exception:  # noqa: BLE001
        db_status = "unreachable"
        status_code = 503

    return jsonify({"status": "ok" if status_code == 200 else "degraded", "database": db_status}), status_code
