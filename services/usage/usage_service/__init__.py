import logging

from flask import Flask

from usage_service.api.health import bp as health_bp
from usage_service.api.usage import bp as usage_bp
from usage_service.config import Config
from usage_service.errors import register_error_handlers
from usage_service.extensions import db
from usage_service.openapi import init_swagger


def create_app(config_object: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    logging.basicConfig(level=getattr(logging, app.config["LOG_LEVEL"], logging.INFO))

    db.init_app(app)
    register_error_handlers(app)
    init_swagger(app)

    app.register_blueprint(health_bp)
    app.register_blueprint(usage_bp)

    with app.app_context():
        db.create_all()

    return app
