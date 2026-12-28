from flask import Blueprint, jsonify, request

from usage_service.errors import AppError
from usage_service.services import usage as usage_service

bp = Blueprint("usage", __name__, url_prefix="/api/v1")


@bp.post("/usage-records")
def create_usage_record():
    """Приём записи об использовании услуги.
    ---
    tags:
      - usage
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
            - usage_id
            - subscriber_id
            - service_type
            - quantity
            - unit
            - occurred_at
    responses:
      201:
        description: Запись создана и тарифицирована
      202:
        description: Запись сохранена, тарификация отложена
      200:
        description: Идемпотентный повтор
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise AppError("INVALID_JSON", "Ожидается JSON-объект")

    correlation_id = request.headers.get("X-Correlation-ID")
    record, status, meta = usage_service.create_usage_record(
        payload, correlation_id=correlation_id
    )

    body = record.to_dict()
    if meta and "error" in meta:
        body["error"] = meta["error"]
    if meta and "charge" in meta:
        body["charge"] = meta["charge"]
    return jsonify(body), status


@bp.get("/usage-records/<string:usage_id>")
def get_usage_record(usage_id: str):
    """Получение записи по usage_id.
    ---
    tags:
      - usage
    parameters:
      - in: path
        name: usage_id
        type: string
        required: true
    responses:
      200:
        description: Запись найдена
      404:
        description: Запись не найдена
    """
    record = usage_service.get_usage_record(usage_id)
    return jsonify(record.to_dict())


@bp.get("/subscribers/<int:subscriber_id>/usage-records")
def list_subscriber_usage(subscriber_id: int):
    """История использования абонента.
    ---
    tags:
      - usage
    parameters:
      - in: path
        name: subscriber_id
        type: integer
        required: true
    responses:
      200:
        description: История использования
    """
    limit = request.args.get("limit", default=100, type=int)
    records = usage_service.list_subscriber_usage(subscriber_id, limit=limit)
    return jsonify([r.to_dict() for r in records])
