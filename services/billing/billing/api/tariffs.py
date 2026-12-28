from flask import Blueprint, jsonify, request

from billing.errors import AppError
from billing.services import rating as rating_service

bp = Blueprint("tariffs", __name__, url_prefix="/api/v1")


@bp.post("/tariffs")
def create_tariff():
    """Создание учебного тарифа.
    ---
    tags:
      - tariffs
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - code
            - voice_price_per_minute_minor
            - data_price_per_mb_minor
          properties:
            code:
              type: string
              example: BASIC
            voice_price_per_minute_minor:
              type: integer
              example: 100
            data_price_per_mb_minor:
              type: integer
              example: 10
            currency:
              type: string
              example: RUB
    responses:
      201:
        description: Тариф создан
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise AppError("INVALID_JSON", "Ожидается JSON-объект")
    tariff = rating_service.create_tariff(payload)
    return jsonify(tariff.to_dict()), 201


@bp.get("/tariffs")
def list_tariffs():
    """Список тарифов.
    ---
    tags:
      - tariffs
    responses:
      200:
        description: Список тарифов
    """
    tariffs = rating_service.list_tariffs()
    return jsonify([t.to_dict() for t in tariffs])


@bp.get("/tariffs/<string:tariff_code>")
def get_tariff(tariff_code: str):
    """Получение тарифа.
    ---
    tags:
      - tariffs
    parameters:
      - in: path
        name: tariff_code
        type: string
        required: true
    responses:
      200:
        description: Тариф найден
      404:
        description: Тариф не найден
    """
    tariff = rating_service.get_tariff(tariff_code)
    return jsonify(tariff.to_dict())
