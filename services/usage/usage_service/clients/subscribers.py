from __future__ import annotations

import httpx

from usage_service.errors import AppError


class SubscribersClient:
    def __init__(self, base_url: str, timeout_seconds: float):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout_seconds

    def get_subscriber(self, subscriber_id: int, correlation_id: str | None = None) -> dict:
        headers = {}
        if correlation_id:
            headers["X-Correlation-ID"] = correlation_id
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(
                    f"{self.base_url}/api/v1/subscribers/{subscriber_id}",
                    headers=headers,
                )
        except httpx.TimeoutException as exc:
            raise AppError(
                "SUBSCRIBERS_SERVICE_UNAVAILABLE",
                "Не удалось проверить абонента: таймаут Subscribers",
                503,
            ) from exc
        except httpx.HTTPError as exc:
            raise AppError(
                "SUBSCRIBERS_SERVICE_UNAVAILABLE",
                "Не удалось проверить абонента: Subscribers недоступен",
                503,
            ) from exc

        if response.status_code == 404:
            raise AppError("SUBSCRIBER_NOT_FOUND", "Абонент не найден", 404)
        if response.status_code >= 500:
            raise AppError(
                "SUBSCRIBERS_SERVICE_UNAVAILABLE",
                "Не удалось проверить абонента: ошибка Subscribers",
                503,
            )
        if response.status_code >= 400:
            raise AppError(
                "SUBSCRIBERS_REQUEST_FAILED",
                "Запрос к Subscribers отклонён",
                502,
            )
        return response.json()
