import logging

from flask import Blueprint, jsonify, request

from billing.errors import AppError
from billing.services import rating as rating_service

bp = Blueprint("rating", __name__)
logger = logging.getLogger(__name__)


@bp.post("/internal/v1/rating-events")
def create_rating_event():
    """Внутренний приём события тарификации.
    ---
    tags:
      - internal
    parameters:
      - in: header
        name: X-Correlation-ID
        type: string
        required: false
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - event_id
            - event_type
            - usage_id
            - subscriber_id
            - tariff_code
            - service_type
            - quantity
            - unit
            - occurred_at
    responses:
      200:
        description: Идемпотентный повтор
      201:
        description: Начисление создано
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise AppError("INVALID_JSON", "Ожидается JSON-объект")

    correlation_id = request.headers.get("X-Correlation-ID")
    charge, created = rating_service.process_rating_event(payload, correlation_id)

    logger.info(
        "usage_rating_completed usage_id=%s charge_id=%s correlation_id=%s",
        charge.usage_id,
        charge.charge_id,
        correlation_id or "-",
    )

    status = 201 if created else 200
    return jsonify(charge.to_dict()), status


@bp.get("/api/v1/subscribers/<int:subscriber_id>/charges")
def list_charges(subscriber_id: int):
    """Начисления абонента.
    ---
    tags:
      - charges
    parameters:
      - in: path
        name: subscriber_id
        type: integer
        required: true
    responses:
      200:
        description: Список начислений
    """
    limit = request.args.get("limit", default=100, type=int)
    charges = rating_service.list_charges(subscriber_id, limit=limit)
    return jsonify([c.to_dict() for c in charges])


@bp.get("/api/v1/subscribers/<int:subscriber_id>/billing-summary")
def billing_summary(subscriber_id: int):
    """Сводка по абоненту.
    ---
    tags:
      - charges
    parameters:
      - in: path
        name: subscriber_id
        type: integer
        required: true
    responses:
      200:
        description: Сводка начислений
    """
    return jsonify(rating_service.billing_summary(subscriber_id))
