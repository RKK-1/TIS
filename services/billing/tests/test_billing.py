VOICE_USAGE = "6ea07812-e904-4a1e-a3a0-c735cb0ec6db"
DATA_USAGE = "cf84f6ad-80cb-4d1b-a275-2fd1f7384fc9"
EVENT_VOICE = "e4d59a68-eaaf-4f0f-a50c-f6e647c32756"
EVENT_DATA = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


def _tariff_payload(**overrides):
    payload = {
        "code": "BASIC",
        "voice_price_per_minute_minor": 100,
        "data_price_per_mb_minor": 10,
        "currency": "RUB",
    }
    payload.update(overrides)
    return payload


def _rating_event(**overrides):
    payload = {
        "event_id": EVENT_VOICE,
        "event_type": "UsageRecorded",
        "usage_id": VOICE_USAGE,
        "subscriber_id": 1,
        "tariff_code": "BASIC",
        "service_type": "voice",
        "quantity": 61,
        "unit": "SECOND",
        "occurred_at": "2026-11-15T10:30:00Z",
    }
    payload.update(overrides)
    return payload


def test_create_tariff(client):
    response = client.post("/api/v1/tariffs", json=_tariff_payload())
    assert response.status_code == 201
    assert response.get_json()["code"] == "BASIC"


def test_voice_up_to_60_seconds_is_one_minute(client):
    client.post("/api/v1/tariffs", json=_tariff_payload())
    response = client.post(
        "/internal/v1/rating-events",
        json=_rating_event(quantity=60, event_id=EVENT_VOICE, usage_id=VOICE_USAGE),
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["billed_units"] == 1
    assert data["amount_minor"] == 100


def test_voice_61_seconds_rounds_to_two_minutes(client):
    client.post("/api/v1/tariffs", json=_tariff_payload())
    response = client.post(
        "/internal/v1/rating-events",
        json=_rating_event(quantity=61),
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["billed_units"] == 2
    assert data["amount_minor"] == 200


def test_data_rating(client):
    client.post("/api/v1/tariffs", json=_tariff_payload())
    response = client.post(
        "/internal/v1/rating-events",
        json=_rating_event(
            event_id=EVENT_DATA,
            usage_id=DATA_USAGE,
            service_type="data",
            quantity=125,
            unit="MEGABYTE",
            occurred_at="2026-11-15T11:00:00Z",
        ),
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["billed_units"] == 125
    assert data["amount_minor"] == 1250


def test_idempotent_usage_id(client):
    client.post("/api/v1/tariffs", json=_tariff_payload())
    first = client.post("/internal/v1/rating-events", json=_rating_event())
    second = client.post(
        "/internal/v1/rating-events",
        json=_rating_event(event_id="11111111-1111-1111-1111-111111111111"),
    )
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.get_json()["charge_id"] == second.get_json()["charge_id"]


def test_unknown_tariff(client):
    response = client.post("/internal/v1/rating-events", json=_rating_event())
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "UNKNOWN_TARIFF"


def test_list_charges_and_summary(client):
    client.post("/api/v1/tariffs", json=_tariff_payload())
    client.post("/internal/v1/rating-events", json=_rating_event(quantity=61))
    client.post(
        "/internal/v1/rating-events",
        json=_rating_event(
            event_id=EVENT_DATA,
            usage_id=DATA_USAGE,
            service_type="data",
            quantity=125,
            unit="MEGABYTE",
        ),
    )

    charges = client.get("/api/v1/subscribers/1/charges")
    assert charges.status_code == 200
    assert len(charges.get_json()) == 2

    summary = client.get("/api/v1/subscribers/1/billing-summary")
    assert summary.status_code == 200
    body = summary.get_json()
    assert body["total_amount_minor"] == 200 + 1250
    assert body["charges_count"] == 2


def test_replay_same_event_does_not_double_charge(client):
    client.post("/api/v1/tariffs", json=_tariff_payload())
    payload = _rating_event(quantity=30)
    client.post("/internal/v1/rating-events", json=payload)
    client.post("/internal/v1/rating-events", json=payload)
    summary = client.get("/api/v1/subscribers/1/billing-summary").get_json()
    assert summary["total_amount_minor"] == 100
    assert summary["charges_count"] == 1
