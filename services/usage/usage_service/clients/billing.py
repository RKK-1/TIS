from __future__ import annotations

import httpx

from usage_service.errors import AppError


class BillingClient:
    def __init__(self, base_url: str, timeout_seconds: float):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout_seconds

    def send_rating_event(self, payload: dict, correlation_id: str | None = None) -> dict:
        headers = {"Content-Type": "application/json"}
        if correlation_id:
            headers["X-Correlation-ID"] = correlation_id
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/internal/v1/rating-events",
                    json=payload,
                    headers=headers,
                )
        except httpx.TimeoutException as exc:
            raise AppError(
                "BILLING_SERVICE_TIMEOUT",
                "Запись сохранена, но результат тарификации временно неизвестен",
                202,
            ) from exc
        except httpx.HTTPError as exc:
            raise AppError(
                "BILLING_SERVICE_UNAVAILABLE",
                "Запись сохранена, но результат тарификации временно неизвестен",
                202,
            ) from exc

        if response.status_code in (200, 201):
            return response.json()

        if response.status_code == 422:
            raise AppError(
                "BILLING_REJECTED",
                "Тарификация отклонена Billing",
                422,
            )

        if response.status_code >= 500:
            raise AppError(
                "BILLING_SERVICE_UNAVAILABLE",
                "Запись сохранена, но результат тарификации временно неизвестен",
                202,
            )

        raise AppError(
            "BILLING_REQUEST_FAILED",
            "Billing отклонил событие тарификации",
            502,
        )
