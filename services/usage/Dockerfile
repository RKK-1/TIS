FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY wheels /wheels
COPY services/usage/requirements.txt .
RUN if ls /wheels/*.whl >/dev/null 2>&1; then \
      pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt; \
    else \
      pip install --no-cache-dir --default-timeout=180 --retries 10 -r requirements.txt; \
    fi \
    && rm -rf /wheels

COPY services/usage/ .

RUN mkdir -p /data

EXPOSE 5002

CMD ["gunicorn", "--bind", "0.0.0.0:5002", "--workers", "2", "--timeout", "30", "wsgi:app"]
