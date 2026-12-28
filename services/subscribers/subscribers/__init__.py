import logging

from flask import Flask

from subscribers.api.health import bp as health_bp
from subscribers.api.subscribers import bp as subscribers_bp
from subscribers.config import Config
from subscribers.errors import register_error_handlers
from subscribers.extensions import db
from subscribers.openapi import init_swagger


def create_app(config_object: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    logging.basicConfig(level=getattr(logging, app.config["LOG_LEVEL"], logging.INFO))

    db.init_app(app)
    register_error_handlers(app)
    init_swagger(app)

    app.register_blueprint(health_bp)
    app.register_blueprint(subscribers_bp)

    with app.app_context():
        db.create_all()

    return app
