from __future__ import annotations

import math
import re

from billing.errors import AppError
from billing.extensions import db
from billing.models.charge import Charge
from billing.models.rating_event import RatingEvent
from billing.models.tariff import Tariff

TARIFF_RE = re.compile(r"^[A-Z0-9_\-]{3,64}$")
UUID_LIKE_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def create_tariff(payload: dict) -> Tariff:
    code = (payload.get("code") or "").strip()
    currency = (payload.get("currency") or "RUB").strip().upper()
    voice = payload.get("voice_price_per_minute_minor")
    data = payload.get("data_price_per_mb_minor")

    if not TARIFF_RE.match(code):
        raise AppError("INVALID_TARIFF_CODE", "Некорректный код тарифа")
    if not isinstance(voice, int) or voice < 0:
        raise AppError("INVALID_VOICE_PRICE", "voice_price_per_minute_minor должен быть целым >= 0")
    if not isinstance(data, int) or data < 0:
        raise AppError("INVALID_DATA_PRICE", "data_price_per_mb_minor должен быть целым >= 0")
    if currency != "RUB":
        raise AppError("INVALID_CURRENCY", "Поддерживается только RUB")

    existing = db.session.get(Tariff, code)
    if existing is not None:
        raise AppError("DUPLICATE_TARIFF", "Тариф с таким кодом уже существует", 409)

    tariff = Tariff(
        code=code,
        voice_price_per_minute_minor=voice,
        data_price_per_mb_minor=data,
        currency=currency,
    )
    db.session.add(tariff)
    db.session.commit()
    return tariff


def get_tariff(tariff_code: str) -> Tariff:
    tariff = db.session.get(Tariff, tariff_code)
    if tariff is None:
        raise AppError("TARIFF_NOT_FOUND", "Тариф не найден", 404)
    return tariff


def list_tariffs() -> list[Tariff]:
    return Tariff.query.order_by(Tariff.code.asc()).all()


def calculate_charge(service_type: str, quantity: int, tariff: Tariff) -> tuple[int, int]:
    """Return (billed_units, amount_minor). Integer-only, deterministic."""
    if service_type == "voice":
        billed_units = int(math.ceil(quantity / 60))
        amount_minor = billed_units * tariff.voice_price_per_minute_minor
        return billed_units, amount_minor
    if service_type == "data":
        billed_units = quantity
        amount_minor = quantity * tariff.data_price_per_mb_minor
        return billed_units, amount_minor
    raise AppError("UNSUPPORTED_SERVICE", f"Неподдерживаемый тип услуги: {service_type}")


def process_rating_event(payload: dict, correlation_id: str | None = None) -> tuple[Charge, bool]:
    """Process rating event. Returns (charge, created_new). Idempotent by usage_id and event_id."""
    event_id = (payload.get("event_id") or "").strip()
    usage_id = (payload.get("usage_id") or "").strip()
    event_type = (payload.get("event_type") or "").strip()
    tariff_code = (payload.get("tariff_code") or "").strip()
    service_type = (payload.get("service_type") or "").strip()
    unit = (payload.get("unit") or "").strip()
    occurred_at = (payload.get("occurred_at") or "").strip()
    subscriber_id = payload.get("subscriber_id")
    quantity = payload.get("quantity")

    if not UUID_LIKE_RE.match(event_id):
        raise AppError("INVALID_EVENT_ID", "event_id должен быть UUID")
    if not UUID_LIKE_RE.match(usage_id):
        raise AppError("INVALID_USAGE_ID", "usage_id должен быть UUID")
    if event_type != "UsageRecorded":
        raise AppError("INVALID_EVENT_TYPE", "Поддерживается только UsageRecorded")
    if not isinstance(subscriber_id, int) or subscriber_id <= 0:
        raise AppError("INVALID_SUBSCRIBER_ID", "subscriber_id должен быть положительным целым")
    if not isinstance(quantity, int) or quantity <= 0:
        raise AppError("INVALID_QUANTITY", "quantity должен быть целым > 0")
    if service_type == "voice" and unit != "SECOND":
        raise AppError("INVALID_UNIT", "Для voice допустима только единица SECOND")
    if service_type == "data" and unit != "MEGABYTE":
        raise AppError("INVALID_UNIT", "Для data допустима только единица MEGABYTE")
    if service_type not in ("voice", "data"):
        raise AppError("UNSUPPORTED_SERVICE", "Допустимы voice и data")
    if not occurred_at:
        raise AppError("INVALID_OCCURRED_AT", "occurred_at обязателен")

    existing_by_usage = Charge.query.filter_by(usage_id=usage_id).first()
    if existing_by_usage is not None:
        return existing_by_usage, False

    existing_event = RatingEvent.query.filter_by(event_id=event_id).first()
    if existing_event is not None:
        charge = Charge.query.filter_by(usage_id=existing_event.usage_id).first()
        if charge is not None:
            return charge, False
        raise AppError("EVENT_WITHOUT_CHARGE", "Событие уже есть, но начисление отсутствует", 409)

    try:
        tariff = get_tariff(tariff_code)
    except AppError as exc:
        if exc.code == "TARIFF_NOT_FOUND":
            raise AppError("UNKNOWN_TARIFF", "Неизвестный тариф", 422) from exc
        raise

    billed_units, amount_minor = calculate_charge(service_type, quantity, tariff)

    event = RatingEvent(
        event_id=event_id,
        event_type=event_type,
        usage_id=usage_id,
        subscriber_id=subscriber_id,
        tariff_code=tariff_code,
        service_type=service_type,
        quantity=quantity,
        unit=unit,
        occurred_at=occurred_at,
        correlation_id=correlation_id,
    )
    charge = Charge(
        usage_id=usage_id,
        subscriber_id=subscriber_id,
        service_type=service_type,
        billed_units=billed_units,
        amount_minor=amount_minor,
        currency=tariff.currency,
        event_id=event_id,
    )

    db.session.add(event)
    db.session.add(charge)
    db.session.commit()
    return charge, True


def list_charges(subscriber_id: int, limit: int = 100) -> list[Charge]:
    limit = max(1, min(limit, 200))
    return (
        Charge.query.filter_by(subscriber_id=subscriber_id)
        .order_by(Charge.charge_id.asc())
        .limit(limit)
        .all()
    )


def billing_summary(subscriber_id: int) -> dict:
    charges = Charge.query.filter_by(subscriber_id=subscriber_id).all()
    total = sum(c.amount_minor for c in charges)
    by_service = {"voice": 0, "data": 0}
    for charge in charges:
        by_service[charge.service_type] = (
            by_service.get(charge.service_type, 0) + charge.amount_minor
        )
    currency = charges[0].currency if charges else "RUB"
    return {
        "subscriber_id": subscriber_id,
        "charges_count": len(charges),
        "total_amount_minor": total,
        "currency": currency,
        "by_service_minor": by_service,
    }
