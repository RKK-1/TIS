#!/usr/bin/env python3
"""Seed учебные тарифы, абоненты и usage-записи для СеверЛинк."""

from __future__ import annotations

import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import httpx

SUBSCRIBERS_URL = os.getenv("SUBSCRIBERS_SERVICE_URL", "http://localhost:5001").rstrip("/")
BILLING_URL = os.getenv("BILLING_SERVICE_URL", "http://localhost:5003").rstrip("/")
USAGE_URL = os.getenv("USAGE_SERVICE_URL", "http://localhost:5002").rstrip("/")
TIMEOUT = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "5"))

TARIFFS = [
    {
        "code": "BASIC",
        "voice_price_per_minute_minor": 100,
        "data_price_per_mb_minor": 10,
        "currency": "RUB",
    },
    {
        "code": "PLUS",
        "voice_price_per_minute_minor": 80,
        "data_price_per_mb_minor": 8,
        "currency": "RUB",
    },
    {
        "code": "DATA-MAX",
        "voice_price_per_minute_minor": 120,
        "data_price_per_mb_minor": 5,
        "currency": "RUB",
    },
]

SUBSCRIBERS = [
    {
        "subscriber_number": "+70000000001",
        "subscriber_reference": "severlink-msk-001",
        "tariff_code": "BASIC",
        "status": "active",
    },
    {
        "subscriber_number": "+70000000002",
        "subscriber_reference": "severlink-spb-014",
        "tariff_code": "PLUS",
        "status": "active",
    },
    {
        "subscriber_number": "+70000000003",
        "subscriber_reference": "severlink-nsk-003",
        "tariff_code": "DATA-MAX",
        "status": "active",
    },
    {
        "subscriber_number": "+70000000004",
        "subscriber_reference": "severlink-ekb-021",
        "tariff_code": "BASIC",
        "status": "suspended",
    },
    {
        "subscriber_number": "+70000000005",
        "subscriber_reference": "severlink-kzn-008",
        "tariff_code": "PLUS",
        "status": "active",
    },
]


def wait_for(url: str, name: str, attempts: int = 30) -> None:
    for i in range(attempts):
        try:
            response = httpx.get(f"{url}/health", timeout=TIMEOUT)
            if response.status_code == 200:
                print(f"[seed] {name} готов")
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    print(f"[seed] {name} недоступен: {url}", file=sys.stderr)
    sys.exit(1)


def ensure_tariffs(client: httpx.Client) -> None:
    for tariff in TARIFFS:
        response = client.post(f"{BILLING_URL}/api/v1/tariffs", json=tariff)
        if response.status_code in (201, 409):
            print(f"[seed] тариф {tariff['code']}: {response.status_code}")
        else:
            print(f"[seed] ошибка тарифа {tariff['code']}: {response.text}", file=sys.stderr)
            sys.exit(1)


def ensure_subscribers(client: httpx.Client) -> list[dict]:
    created: list[dict] = []
    existing = client.get(f"{SUBSCRIBERS_URL}/api/v1/subscribers")
    by_number = {
        item["subscriber_number"]: item for item in existing.json()
    } if existing.status_code == 200 else {}

    for payload in SUBSCRIBERS:
        if payload["subscriber_number"] in by_number:
            created.append(by_number[payload["subscriber_number"]])
            print(f"[seed] абонент уже есть: {payload['subscriber_number']}")
            continue
        response = client.post(f"{SUBSCRIBERS_URL}/api/v1/subscribers", json=payload)
        if response.status_code == 201:
            created.append(response.json())
            print(f"[seed] абонент создан: {payload['subscriber_number']}")
        else:
            print(f"[seed] ошибка абонента: {response.text}", file=sys.stderr)
            sys.exit(1)
    return created


def seed_usage(client: httpx.Client, subscribers: list[dict]) -> None:
    active = [s for s in subscribers if s["status"] == "active"]
    base = datetime(2026, 11, 15, 10, 0, tzinfo=timezone.utc)

    samples = [
        ("voice", 45, "SECOND"),
        ("voice", 61, "SECOND"),
        ("data", 32, "MEGABYTE"),
        ("data", 128, "MEGABYTE"),
        ("voice", 15, "SECOND"),
        ("data", 50, "MEGABYTE"),
    ]

    for index, subscriber in enumerate(active[:4]):
        for offset, (service_type, quantity, unit) in enumerate(samples[: 3 + index % 2]):
            # Deterministic UUIDs for idempotent re-seeding
            usage_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"severlink-seed:{subscriber['id']}:{service_type}:{offset}",
                )
            )
            occurred_at = (base + timedelta(hours=index, minutes=offset * 12)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
            payload = {
                "usage_id": usage_id,
                "subscriber_id": subscriber["id"],
                "service_type": service_type,
                "quantity": quantity,
                "unit": unit,
                "occurred_at": occurred_at,
            }
            response = client.post(
                f"{USAGE_URL}/api/v1/usage-records",
                json=payload,
                headers={"X-Correlation-ID": f"seed-{subscriber['id']}-{offset}"},
            )
            print(
                f"[seed] usage {usage_id[:8]}… "
                f"sub={subscriber['id']} -> {response.status_code}"
            )


def main() -> None:
    wait_for(SUBSCRIBERS_URL, "subscribers")
    wait_for(BILLING_URL, "billing")
    wait_for(USAGE_URL, "usage")

    with httpx.Client(timeout=TIMEOUT) as client:
        ensure_tariffs(client)
        subscribers = ensure_subscribers(client)
        seed_usage(client, subscribers)

    print("[seed] готово")


if __name__ == "__main__":
    main()
