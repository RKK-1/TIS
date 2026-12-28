from unittest.mock import MagicMock

import pytest

from usage_service.errors import AppError
from usage_service.services import usage as usage_svc
import usage_service.api.usage as api_usage

VOICE_ID = "6ea07812-e904-4a1e-a3a0-c735cb0ec6db"
DATA_ID = "cf84f6ad-80cb-4d1b-a275-2fd1f7384fc9"


def _voice_payload(**overrides):
    payload = {
        "usage_id": VOICE_ID,
        "subscriber_id": 1,
        "service_type": "voice",
        "quantity": 61,
        "unit": "SECOND",
        "occurred_at": "2026-11-15T10:30:00Z",
    }
    payload.update(overrides)
    return payload


def _data_payload(**overrides):
    payload = {
        "usage_id": DATA_ID,
        "subscriber_id": 1,
        "service_type": "data",
        "quantity": 125,
        "unit": "MEGABYTE",
        "occurred_at": "2026-11-15T11:00:00Z",
    }
    payload.update(overrides)
    return payload


def _active_subscriber():
    return {
        "id": 1,
        "subscriber_number": "+70000000001",
        "subscriber_reference": "subscriber-test-001",
        "tariff_code": "BASIC",
        "status": "active",
    }


def _clients(subscriber=None, charge=None, subscriber_error=None, billing_error=None):
    subscribers = MagicMock()
    billing = MagicMock()
    if subscriber_error:
        subscribers.get_subscriber.side_effect = subscriber_error
    else:
        subscribers.get_subscriber.return_value = subscriber or _active_subscriber()

    if billing_error:
        billing.send_rating_event.side_effect = billing_error
    else:
        billing.send_rating_event.return_value = charge or {
            "charge_id": 1,
            "usage_id": VOICE_ID,
            "subscriber_id": 1,
            "service_type": "voice",
            "billed_units": 2,
            "amount_minor": 200,
            "currency": "RUB",
        }
    return subscribers, billing


def test_save_voice_call(app):
    subscribers, billing = _clients()
    with app.app_context():
        record, status, meta = usage_svc.create_usage_record(
            _voice_payload(),
            correlation_id="req-test-001",
            subscribers_client=subscribers,
            billing_client=billing,
        )
        assert status == 201
        assert record.status == "rated"
        assert meta["charge"]["amount_minor"] == 200


def test_save_data_transfer(app):
    subscribers, billing = _clients(
        charge={
            "charge_id": 2,
            "usage_id": DATA_ID,
            "subscriber_id": 1,
            "service_type": "data",
            "billed_units": 125,
            "amount_minor": 1250,
            "currency": "RUB",
        }
    )
    with app.app_context():
        record, status, _ = usage_svc.create_usage_record(
            _data_payload(),
            correlation_id="req-test-002",
            subscribers_client=subscribers,
            billing_client=billing,
        )
        assert status == 201
        assert record.service_type == "data"
        assert record.status == "rated"


def test_reject_unknown_subscriber(app):
    subscribers, billing = _clients(
        subscriber_error=AppError("SUBSCRIBER_NOT_FOUND", "Абонент не найден", 404)
    )
    with app.app_context():
        with pytest.raises(AppError) as exc:
            usage_svc.create_usage_record(
                _voice_payload(),
                correlation_id=None,
                subscribers_client=subscribers,
                billing_client=billing,
            )
        assert exc.value.code == "SUBSCRIBER_NOT_FOUND"


def test_reject_suspended_subscriber(app):
    suspended = _active_subscriber()
    suspended["status"] = "suspended"
    subscribers, billing = _clients(subscriber=suspended)
    with app.app_context():
        with pytest.raises(AppError) as exc:
            usage_svc.create_usage_record(
                _voice_payload(),
                correlation_id=None,
                subscribers_client=subscribers,
                billing_client=billing,
            )
        assert exc.value.code == "SUBSCRIBER_NOT_ACTIVE"


def test_reject_unsupported_service(app):
    subscribers, billing = _clients()
    with app.app_context():
        with pytest.raises(AppError) as exc:
            usage_svc.create_usage_record(
                _voice_payload(service_type="sms", unit="SECOND"),
                correlation_id=None,
                subscribers_client=subscribers,
                billing_client=billing,
            )
        assert exc.value.code == "UNSUPPORTED_SERVICE"


def test_reject_invalid_unit(app):
    subscribers, billing = _clients()
    with app.app_context():
        with pytest.raises(AppError) as exc:
            usage_svc.create_usage_record(
                _voice_payload(unit="MINUTE"),
                correlation_id=None,
                subscribers_client=subscribers,
                billing_client=billing,
            )
        assert exc.value.code == "INVALID_UNIT"


@pytest.mark.parametrize("quantity", [0, -5])
def test_reject_non_positive_quantity(app, quantity):
    subscribers, billing = _clients()
    with app.app_context():
        with pytest.raises(AppError) as exc:
            usage_svc.create_usage_record(
                _voice_payload(quantity=quantity),
                correlation_id=None,
                subscribers_client=subscribers,
                billing_client=billing,
            )
        assert exc.value.code == "INVALID_QUANTITY"


def test_idempotent_usage_id(app):
    subscribers, billing = _clients()
    with app.app_context():
        first, status1, _ = usage_svc.create_usage_record(
            _voice_payload(),
            correlation_id="c1",
            subscribers_client=subscribers,
            billing_client=billing,
        )
        second, status2, _ = usage_svc.create_usage_record(
            _voice_payload(),
            correlation_id="c2",
            subscribers_client=subscribers,
            billing_client=billing,
        )
        assert status1 == 201
        assert status2 == 200
        assert first.usage_id == second.usage_id
        assert billing.send_rating_event.call_count == 1


def test_subscribers_unavailable(app):
    subscribers, billing = _clients(
        subscriber_error=AppError(
            "SUBSCRIBERS_SERVICE_UNAVAILABLE",
            "Не удалось проверить абонента: Subscribers недоступен",
            503,
        )
    )
    with app.app_context():
        with pytest.raises(AppError) as exc:
            usage_svc.create_usage_record(
                _voice_payload(),
                correlation_id=None,
                subscribers_client=subscribers,
                billing_client=billing,
            )
        assert exc.value.code == "SUBSCRIBERS_SERVICE_UNAVAILABLE"


def test_billing_timeout_keeps_pending(app):
    subscribers, billing = _clients(
        billing_error=AppError(
            "BILLING_SERVICE_TIMEOUT",
            "Запись сохранена, но результат тарификации временно неизвестен",
            202,
        )
    )
    with app.app_context():
        record, status, meta = usage_svc.create_usage_record(
            _voice_payload(),
            correlation_id="req-timeout",
            subscribers_client=subscribers,
            billing_client=billing,
        )
        assert status == 202
        assert record.status == "rating_pending"
        assert meta["error"]["code"] == "BILLING_SERVICE_TIMEOUT"


def test_http_endpoints(client, monkeypatch):
    subscribers, billing = _clients()
    original = usage_svc.create_usage_record

    def fake_create(payload, correlation_id=None):
        return original(
            payload,
            correlation_id=correlation_id,
            subscribers_client=subscribers,
            billing_client=billing,
        )

    monkeypatch.setattr(api_usage.usage_service, "create_usage_record", fake_create)

    response = client.post(
        "/api/v1/usage-records",
        json=_voice_payload(),
        headers={"X-Correlation-ID": "req-http-001"},
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "rated"

    got = client.get(f"/api/v1/usage-records/{VOICE_ID}")
    assert got.status_code == 200

    listed = client.get("/api/v1/subscribers/1/usage-records")
    assert listed.status_code == 200
    assert len(listed.get_json()) == 1
