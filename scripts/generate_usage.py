#!/usr/bin/env python3
"""Генератор синтетических usage-записей (CDR) для СеверЛинк."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone

import httpx

USAGE_URL = os.getenv("USAGE_SERVICE_URL", "http://localhost:5002").rstrip("/")
SUBSCRIBERS_URL = os.getenv("SUBSCRIBERS_SERVICE_URL", "http://localhost:5001").rstrip("/")
TIMEOUT = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "5"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Генерация синтетических записей использования услуг"
    )
    parser.add_argument("--count", type=int, default=20, help="Количество записей")
    parser.add_argument(
        "--subscriber-id",
        type=int,
        action="append",
        dest="subscriber_ids",
        help="ID абонента (можно указать несколько раз). По умолчанию — все active.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Только вывести JSON, без отправки в Usage",
    )
    parser.add_argument("--seed", type=int, default=42, help="Seed для random")
    return parser.parse_args()


def load_active_subscribers(client: httpx.Client) -> list[int]:
    response = client.get(f"{SUBSCRIBERS_URL}/api/v1/subscribers")
    response.raise_for_status()
    return [item["id"] for item in response.json() if item.get("status") == "active"]


def generate_records(subscriber_ids: list[int], count: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    base = datetime.now(timezone.utc) - timedelta(days=1)
    records: list[dict] = []
    for i in range(count):
        service_type = rng.choice(["voice", "data"])
        if service_type == "voice":
            quantity = rng.randint(1, 600)
            unit = "SECOND"
        else:
            quantity = rng.randint(1, 500)
            unit = "MEGABYTE"
        occurred_at = (base + timedelta(minutes=i * 7 + rng.randint(0, 5))).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        records.append(
            {
                "usage_id": str(uuid.uuid4()),
                "subscriber_id": rng.choice(subscriber_ids),
                "service_type": service_type,
                "quantity": quantity,
                "unit": unit,
                "occurred_at": occurred_at,
            }
        )
    return records


def main() -> None:
    args = parse_args()
    with httpx.Client(timeout=TIMEOUT) as client:
        subscriber_ids = args.subscriber_ids or load_active_subscribers(client)
        if not subscriber_ids:
            print("Нет активных абонентов для генерации", file=sys.stderr)
            sys.exit(1)

        records = generate_records(subscriber_ids, args.count, args.seed)
        if args.dry_run:
            print(json.dumps(records, ensure_ascii=False, indent=2))
            return

        ok = 0
        for index, payload in enumerate(records):
            response = client.post(
                f"{USAGE_URL}/api/v1/usage-records",
                json=payload,
                headers={"X-Correlation-ID": f"gen-{index:04d}"},
            )
            status = response.status_code
            if status in (200, 201, 202):
                ok += 1
            print(f"{payload['usage_id']} -> {status}")
        print(f"Отправлено успешно: {ok}/{len(records)}")


if __name__ == "__main__":
    main()
