"""Интеграционный сценарий через in-process Flask apps и адаптеры клиентов."""

from __future__ import annotations

import uuid

import pytest

from billing import create_app as create_billing_app
from billing.extensions import db as billing_db
from subscribers import create_app as create_subscribers_app
from subscribers.extensions import db as subscribers_db
from usage_service import create_app as create_usage_app
from usage_service.errors import AppError as UsageAppError
from usage_service.extensions import db as usage_db
from usage_service.services import usage as usage_svc


class SubscribersTestConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 64 * 1024
    LOG_LEVEL = "WARNING"


class BillingTestConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 64 * 1024
    LOG_LEVEL = "WARNING"


class UsageTestConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 64 * 1024
    LOG_LEVEL = "WARNING"
    SUBSCRIBERS_SERVICE_URL = "http://subscribers.test"
    BILLING_SERVICE_URL = "http://billing.test"
    REQUEST_TIMEOUT_SECONDS = 1.0


class FlaskSubscribersAdapter:
    def __init__(self, client):
        self.client = client

    def get_subscriber(self, subscriber_id: int, correlation_id=None):
        response = self.client.get(f"/api/v1/subscribers/{subscriber_id}")
        if response.status_code == 404:
            raise UsageAppError("SUBSCRIBER_NOT_FOUND", "Абонент не найден", 404)
        if response.status_code >= 400:
            raise UsageAppError(
                "SUBSCRIBERS_SERVICE_UNAVAILABLE",
                "Subscribers недоступен",
                503,
            )
        return response.get_json()


class FlaskBillingAdapter:
    def __init__(self, client):
        self.client = client

    def send_rating_event(self, payload: dict, correlation_id=None):
        headers = {}
        if correlation_id:
            headers["X-Correlation-ID"] = correlation_id
        response = self.client.post(
            "/internal/v1/rating-events", json=payload, headers=headers
        )
        if response.status_code in (200, 201):
            return response.get_json()
        if response.status_code == 422:
            raise UsageAppError("BILLING_REJECTED", "Тарификация отклонена", 422)
        raise UsageAppError(
            "BILLING_SERVICE_UNAVAILABLE",
            "Billing недоступен",
            202,
        )


@pytest.fixture()
def ecosystem():
    subscribers_app = create_subscribers_app(SubscribersTestConfig)
    billing_app = create_billing_app(BillingTestConfig)
    usage_app = create_usage_app(UsageTestConfig)

    subscribers_client = subscribers_app.test_client()
    billing_client = billing_app.test_client()

    subscribers_adapter = FlaskSubscribersAdapter(subscribers_client)
    billing_adapter = FlaskBillingAdapter(billing_client)

    def wired_create(payload, correlation_id=None):
        return usage_svc.create_usage_record(
            payload,
            correlation_id=correlation_id,
            subscribers_client=subscribers_adapter,
            billing_client=billing_adapter,
        )

    with subscribers_app.app_context():
        subscribers_db.create_all()
    with billing_app.app_context():
        billing_db.create_all()
    with usage_app.app_context():
        usage_db.create_all()

    yield {
        "subscribers": subscribers_client,
        "billing": billing_client,
        "usage_app": usage_app,
        "wired_create": wired_create,
    }

    with usage_app.app_context():
        usage_db.session.remove()
        usage_db.drop_all()
    with billing_app.app_context():
        billing_db.session.remove()
        billing_db.drop_all()
    with subscribers_app.app_context():
        subscribers_db.session.remove()
        subscribers_db.drop_all()


def test_end_to_end_rating_flow(ecosystem):
    subscribers = ecosystem["subscribers"]
    billing = ecosystem["billing"]
    wired_create = ecosystem["wired_create"]
    usage_app = ecosystem["usage_app"]

    tariff = billing.post(
        "/api/v1/tariffs",
        json={
            "code": "BASIC",
            "voice_price_per_minute_minor": 100,
            "data_price_per_mb_minor": 10,
            "currency": "RUB",
        },
    )
    assert tariff.status_code == 201

    subscriber = subscribers.post(
        "/api/v1/subscribers",
        json={
            "subscriber_number": "+70000000001",
            "subscriber_reference": "subscriber-test-001",
            "tariff_code": "BASIC",
        },
    )
    assert subscriber.status_code == 201
    subscriber_id = subscriber.get_json()["id"]

    voice_id = str(uuid.uuid4())
    data_id = str(uuid.uuid4())

    with usage_app.app_context():
        voice_record, voice_status, _ = wired_create(
            {
                "usage_id": voice_id,
                "subscriber_id": subscriber_id,
                "service_type": "voice",
                "quantity": 61,
                "unit": "SECOND",
                "occurred_at": "2026-11-15T10:30:00Z",
            },
            correlation_id="int-voice",
        )
        data_record, data_status, _ = wired_create(
            {
                "usage_id": data_id,
                "subscriber_id": subscriber_id,
                "service_type": "data",
                "quantity": 125,
                "unit": "MEGABYTE",
                "occurred_at": "2026-11-15T11:00:00Z",
            },
            correlation_id="int-data",
        )
        voice_rated = voice_record.status
        data_rated = data_record.status

    assert voice_status == 201
    assert data_status == 201
    assert voice_rated == "rated"
    assert data_rated == "rated"

    charges = billing.get(f"/api/v1/subscribers/{subscriber_id}/charges")
    assert charges.status_code == 200
    assert len(charges.get_json()) == 2

    summary = billing.get(f"/api/v1/subscribers/{subscriber_id}/billing-summary")
    body = summary.get_json()
    assert body["total_amount_minor"] == 200 + 1250

    with usage_app.app_context():
        _, replay_status, _ = wired_create(
            {
                "usage_id": voice_id,
                "subscriber_id": subscriber_id,
                "service_type": "voice",
                "quantity": 61,
                "unit": "SECOND",
                "occurred_at": "2026-11-15T10:30:00Z",
            },
            correlation_id="int-replay",
        )
    assert replay_status == 200

    summary_after = billing.get(
        f"/api/v1/subscribers/{subscriber_id}/billing-summary"
    ).get_json()
    assert summary_after["total_amount_minor"] == body["total_amount_minor"]
