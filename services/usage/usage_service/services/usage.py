from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from flask import current_app

from usage_service.clients.billing import BillingClient
from usage_service.clients.subscribers import SubscribersClient
from usage_service.errors import AppError
from usage_service.extensions import db
from usage_service.models.usage_record import ALLOWED_PAIRS, UsageRecord

UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def _parse_occurred_at(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        raise AppError("INVALID_OCCURRED_AT", "occurred_at обязателен (ISO 8601 с таймзоной)")
    try:
        if raw.endswith("Z"):
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise AppError(
            "INVALID_OCCURRED_AT",
            "occurred_at должен быть ISO 8601 с таймзоной",
        ) from exc
    if dt.tzinfo is None:
        raise AppError(
            "INVALID_OCCURRED_AT",
            "occurred_at должен содержать часовой пояс",
        )
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _validate_payload(payload: dict) -> dict:
    usage_id = (payload.get("usage_id") or "").strip()
    service_type = (payload.get("service_type") or "").strip()
    unit = (payload.get("unit") or "").strip()
    subscriber_id = payload.get("subscriber_id")
    quantity = payload.get("quantity")

    if not UUID_RE.match(usage_id):
        raise AppError("INVALID_USAGE_ID", "usage_id должен быть UUID")
    if not isinstance(subscriber_id, int) or subscriber_id <= 0:
        raise AppError("INVALID_SUBSCRIBER_ID", "subscriber_id должен быть положительным целым")
    if service_type not in ("voice", "data"):
        raise AppError("UNSUPPORTED_SERVICE", "Допустимы только voice и data")
    if (service_type, unit) not in ALLOWED_PAIRS:
        raise AppError(
            "INVALID_UNIT",
            f"Недопустимая единица измерения для {service_type}: {unit}",
        )
    if not isinstance(quantity, int) or quantity <= 0:
        raise AppError("INVALID_QUANTITY", "quantity должен быть целым числом > 0")

    occurred_at = _parse_occurred_at(payload.get("occurred_at"))
    return {
        "usage_id": usage_id,
        "subscriber_id": subscriber_id,
        "service_type": service_type,
        "quantity": quantity,
        "unit": unit,
        "occurred_at": occurred_at,
    }


def get_usage_record(usage_id: str) -> UsageRecord:
    record = UsageRecord.query.filter_by(usage_id=usage_id).first()
    if record is None:
        raise AppError("USAGE_NOT_FOUND", "Запись использования не найдена", 404)
    return record


def list_subscriber_usage(subscriber_id: int, limit: int = 100) -> list[UsageRecord]:
    limit = max(1, min(limit, 200))
    return (
        UsageRecord.query.filter_by(subscriber_id=subscriber_id)
        .order_by(UsageRecord.id.desc())
        .limit(limit)
        .all()
    )


def create_usage_record(
    payload: dict,
    correlation_id: str | None,
    subscribers_client: SubscribersClient | None = None,
    billing_client: BillingClient | None = None,
) -> tuple[UsageRecord, int, dict | None]:
    validated = _validate_payload(payload)

    existing = UsageRecord.query.filter_by(usage_id=validated["usage_id"]).first()
    if existing is not None:
        # Idempotent replay with the same usage_id — do not create a new record.
        if existing.status == "rating_pending":
            return _retry_rating(existing, correlation_id, billing_client)
        return existing, 200, None

    subscribers = subscribers_client or SubscribersClient(
        current_app.config["SUBSCRIBERS_SERVICE_URL"],
        current_app.config["REQUEST_TIMEOUT_SECONDS"],
    )
    billing = billing_client or BillingClient(
        current_app.config["BILLING_SERVICE_URL"],
        current_app.config["REQUEST_TIMEOUT_SECONDS"],
    )

    subscriber = subscribers.get_subscriber(
        validated["subscriber_id"], correlation_id=correlation_id
    )
    if subscriber.get("status") != "active":
        raise AppError(
            "SUBSCRIBER_NOT_ACTIVE",
            "Записи об использовании принимаются только для активных абонентов",
            409,
        )

    tariff_code = subscriber.get("tariff_code")
    record = UsageRecord(
        usage_id=validated["usage_id"],
        subscriber_id=validated["subscriber_id"],
        service_type=validated["service_type"],
        quantity=validated["quantity"],
        unit=validated["unit"],
        occurred_at=validated["occurred_at"],
        status="rating_pending",
        correlation_id=correlation_id,
        tariff_code=tariff_code,
    )
    db.session.add(record)
    db.session.commit()

    return _send_to_billing(record, correlation_id, billing)


def _retry_rating(
    record: UsageRecord,
    correlation_id: str | None,
    billing_client: BillingClient | None,
) -> tuple[UsageRecord, int, dict | None]:
    billing = billing_client or BillingClient(
        current_app.config["BILLING_SERVICE_URL"],
        current_app.config["REQUEST_TIMEOUT_SECONDS"],
    )
    return _send_to_billing(record, correlation_id or record.correlation_id, billing)


def _send_to_billing(
    record: UsageRecord,
    correlation_id: str | None,
    billing: BillingClient,
) -> tuple[UsageRecord, int, dict | None]:
    event_payload = {
        "event_id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"usage:{record.usage_id}")),
        "event_type": "UsageRecorded",
        "usage_id": record.usage_id,
        "subscriber_id": record.subscriber_id,
        "tariff_code": record.tariff_code,
        "service_type": record.service_type,
        "quantity": record.quantity,
        "unit": record.unit,
        "occurred_at": record.occurred_at,
    }

    try:
        charge = billing.send_rating_event(event_payload, correlation_id=correlation_id)
        record.status = "rated"
        db.session.commit()
        return record, 201, {"charge": charge}
    except AppError as exc:
        if exc.code in ("BILLING_SERVICE_TIMEOUT", "BILLING_SERVICE_UNAVAILABLE"):
            # Keep rating_pending; return 202 with stored record.
            db.session.commit()
            return record, 202, {
                "error": {"code": exc.code, "message": exc.message}
            }
        if exc.code == "BILLING_REJECTED":
            record.status = "rejected"
            db.session.commit()
            raise AppError(
                "RATING_REJECTED",
                "Тарификация отклонена",
                422,
            ) from exc
        raise
