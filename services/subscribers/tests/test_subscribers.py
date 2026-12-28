def _create_payload(**overrides):
    payload = {
        "subscriber_number": "+70000000001",
        "subscriber_reference": "subscriber-test-001",
        "tariff_code": "BASIC",
    }
    payload.update(overrides)
    return payload


def test_create_subscriber(client):
    response = client.post("/api/v1/subscribers", json=_create_payload())
    assert response.status_code == 201
    data = response.get_json()
    assert data["id"] == 1
    assert data["status"] == "active"
    assert data["subscriber_id"] == data["id"]
    assert set(data.keys()) == {
        "id",
        "subscriber_id",
        "subscriber_number",
        "subscriber_reference",
        "tariff_code",
        "status",
    }


def test_list_subscribers(client):
    client.post("/api/v1/subscribers", json=_create_payload())
    client.post(
        "/api/v1/subscribers",
        json=_create_payload(
            subscriber_number="+70000000002",
            subscriber_reference="subscriber-test-002",
        ),
    )
    response = client.get("/api/v1/subscribers")
    assert response.status_code == 200
    assert len(response.get_json()) == 2


def test_get_existing_subscriber(client):
    created = client.post("/api/v1/subscribers", json=_create_payload()).get_json()
    response = client.get(f"/api/v1/subscribers/{created['id']}")
    assert response.status_code == 200
    assert response.get_json()["subscriber_number"] == "+70000000001"


def test_get_missing_subscriber(client):
    response = client.get("/api/v1/subscribers/999")
    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "SUBSCRIBER_NOT_FOUND"


def test_reject_duplicate_number(client):
    client.post("/api/v1/subscribers", json=_create_payload())
    response = client.post("/api/v1/subscribers", json=_create_payload())
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "DUPLICATE_SUBSCRIBER_NUMBER"


def test_suspend_and_activate(client):
    created = client.post("/api/v1/subscribers", json=_create_payload()).get_json()
    suspended = client.patch(
        f"/api/v1/subscribers/{created['id']}/status",
        json={"status": "suspended"},
    )
    assert suspended.status_code == 200
    assert suspended.get_json()["status"] == "suspended"

    active = client.patch(
        f"/api/v1/subscribers/{created['id']}/status",
        json={"status": "active"},
    )
    assert active.status_code == 200
    assert active.get_json()["status"] == "active"


def test_reject_unknown_status(client):
    created = client.post("/api/v1/subscribers", json=_create_payload()).get_json()
    response = client.patch(
        f"/api/v1/subscribers/{created['id']}/status",
        json={"status": "banned"},
    )
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_STATUS"


def test_response_has_no_extra_fields(client):
    response = client.post("/api/v1/subscribers", json=_create_payload())
    data = response.get_json()
    assert "password" not in data
    assert "imsi" not in data
    assert "imei" not in data
