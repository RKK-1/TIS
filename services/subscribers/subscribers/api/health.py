from flask import Blueprint, jsonify

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    """Health check.
    ---
    tags:
      - system
    responses:
      200:
        description: Service is healthy
    """
    return jsonify({"status": "ok", "service": "subscribers"})
