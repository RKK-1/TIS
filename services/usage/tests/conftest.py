import pytest

from usage_service import create_app
from usage_service.extensions import db


class TestConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 64 * 1024
    LOG_LEVEL = "WARNING"
    SUBSCRIBERS_SERVICE_URL = "http://subscribers.test"
    BILLING_SERVICE_URL = "http://billing.test"
    REQUEST_TIMEOUT_SECONDS = 0.5


@pytest.fixture()
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
