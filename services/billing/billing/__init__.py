import logging

from flask import Flask

from billing.api.health import bp as health_bp
from billing.api.rating import bp as rating_bp
from billing.api.tariffs import bp as tariffs_bp
from billing.config import Config
from billing.errors import register_error_handlers
from billing.extensions import db
from billing.openapi import init_swagger


def create_app(config_object: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    logging.basicConfig(level=getattr(logging, app.config["LOG_LEVEL"], logging.INFO))

    db.init_app(app)
    register_error_handlers(app)
    init_swagger(app)

    app.register_blueprint(health_bp)
    app.register_blueprint(tariffs_bp)
    app.register_blueprint(rating_bp)

    with app.app_context():
        db.create_all()

    return app
