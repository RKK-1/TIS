from flask import Blueprint, jsonify, request

from subscribers.errors import AppError
from subscribers.services import subscribers as subscriber_service

bp = Blueprint("subscribers", __name__, url_prefix="/api/v1")


@bp.get("/subscribers")
def list_subscribers():
    """Список абонентов.
    ---
    tags:
      - subscribers
    responses:
      200:
        description: Список абонентов
    """
    items = subscriber_service.list_subscribers()
    return jsonify([item.to_dict() for item in items])


@bp.post("/subscribers")
def create_subscriber():
    """Регистрация абонента.
    ---
    tags:
      - subscribers
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - subscriber_number
            - subscriber_reference
            - tariff_code
          properties:
            subscriber_number:
              type: string
              example: "+70000000001"
            subscriber_reference:
              type: string
              example: "subscriber-test-001"
            tariff_code:
              type: string
              example: "BASIC"
            status:
              type: string
              enum: [active, suspended, closed]
    responses:
      201:
        description: Абонент создан
      409:
        description: Дубликат номера
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise AppError("INVALID_JSON", "Ожидается JSON-объект")
    subscriber = subscriber_service.create_subscriber(payload)
    return jsonify(subscriber.to_dict()), 201


@bp.get("/subscribers/<int:subscriber_id>")
def get_subscriber(subscriber_id: int):
    """Получение абонента по id.
    ---
    tags:
      - subscribers
    parameters:
      - in: path
        name: subscriber_id
        type: integer
        required: true
    responses:
      200:
        description: Абонент найден
      404:
        description: Абонент не найден
    """
    subscriber = subscriber_service.get_subscriber(subscriber_id)
    return jsonify(subscriber.to_dict())


@bp.patch("/subscribers/<int:subscriber_id>/status")
def patch_status(subscriber_id: int):
    """Смена статуса абонента.
    ---
    tags:
      - subscribers
    parameters:
      - in: path
        name: subscriber_id
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [status]
          properties:
            status:
              type: string
              enum: [active, suspended, closed]
    responses:
      200:
        description: Статус обновлён
      400:
        description: Неизвестный статус
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise AppError("INVALID_JSON", "Ожидается JSON-объект")
    subscriber = subscriber_service.update_status(
        subscriber_id, payload.get("status")
    )
    return jsonify(subscriber.to_dict())
