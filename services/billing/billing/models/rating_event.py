from billing.extensions import db


class RatingEvent(db.Model):
    __tablename__ = "rating_events"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    event_type = db.Column(db.String(64), nullable=False)
    usage_id = db.Column(db.String(64), nullable=False, index=True)
    subscriber_id = db.Column(db.Integer, nullable=False, index=True)
    tariff_code = db.Column(db.String(64), nullable=False)
    service_type = db.Column(db.String(16), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit = db.Column(db.String(16), nullable=False)
    occurred_at = db.Column(db.String(64), nullable=False)
    correlation_id = db.Column(db.String(128), nullable=True)
