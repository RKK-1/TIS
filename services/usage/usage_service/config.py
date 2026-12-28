import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///usage.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 64 * 1024
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    SUBSCRIBERS_SERVICE_URL = os.getenv(
        "SUBSCRIBERS_SERVICE_URL", "http://localhost:5001"
    )
    BILLING_SERVICE_URL = os.getenv(
        "BILLING_SERVICE_URL", "http://localhost:5003"
    )
    REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "3"))
