from __future__ import annotations

import re

from subscribers.errors import AppError
from subscribers.extensions import db
from subscribers.models.subscriber import ALLOWED_STATUSES, Subscriber

REFERENCE_RE = re.compile(r"^[A-Za-z0-9_\-]{3,64}$")
TARIFF_RE = re.compile(r"^[A-Z0-9_\-]{3,64}$")
NUMBER_RE = re.compile(r"^[+\d][\d\- ()]{2,31}$")


def list_subscribers() -> list[Subscriber]:
    return Subscriber.query.order_by(Subscriber.id.asc()).all()


def get_subscriber(subscriber_id: int) -> Subscriber:
    subscriber = db.session.get(Subscriber, subscriber_id)
    if subscriber is None:
        raise AppError("SUBSCRIBER_NOT_FOUND", "Абонент не найден", 404)
    return subscriber


def create_subscriber(payload: dict) -> Subscriber:
    number = (payload.get("subscriber_number") or "").strip()
    reference = (payload.get("subscriber_reference") or "").strip()
    tariff_code = (payload.get("tariff_code") or "").strip()
    status = (payload.get("status") or "active").strip()

    if not NUMBER_RE.match(number):
        raise AppError(
            "INVALID_SUBSCRIBER_NUMBER",
            "Некорректный номер абонента (3–32 символа, цифры, допускается +)",
        )
    if not REFERENCE_RE.match(reference):
        raise AppError("INVALID_REFERENCE", "Некорректный subscriber_reference")
    if not TARIFF_RE.match(tariff_code):
        raise AppError("INVALID_TARIFF_CODE", "Некорректный tariff_code")
    if status not in ALLOWED_STATUSES:
        raise AppError("INVALID_STATUS", f"Неизвестный статус: {status}")

    existing = Subscriber.query.filter_by(subscriber_number=number).first()
    if existing is not None:
        raise AppError(
            "DUPLICATE_SUBSCRIBER_NUMBER",
            "Абонент с таким номером уже существует",
            409,
        )

    subscriber = Subscriber(
        subscriber_number=number,
        subscriber_reference=reference,
        tariff_code=tariff_code,
        status=status,
    )
    db.session.add(subscriber)
    db.session.commit()
    return subscriber


def update_status(subscriber_id: int, status: str) -> Subscriber:
    status = (status or "").strip()
    if status not in ALLOWED_STATUSES:
        raise AppError("INVALID_STATUS", f"Неизвестный статус: {status}")

    subscriber = get_subscriber(subscriber_id)
    subscriber.status = status
    db.session.commit()
    return subscriber
