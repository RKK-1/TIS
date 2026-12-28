from usage_service.extensions import db

ALLOWED_PAIRS = {
    ("voice", "SECOND"),
    ("data", "MEGABYTE"),
}

USAGE_STATUSES = ("rating_pending", "rated", "rejected")


class UsageRecord(db.Model):
    __tablename__ = "usage_records"

    id = db.Column(db.Integer, primary_key=True)
    usage_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    subscriber_id = db.Column(db.Integer, nullable=False, index=True)
    service_type = db.Column(db.String(16), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit = db.Column(db.String(16), nullable=False)
    occurred_at = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="rating_pending")
    correlation_id = db.Column(db.String(128), nullable=True)
    tariff_code = db.Column(db.String(64), nullable=True)

    def to_dict(self) -> dict:
        return {
            "usage_id": self.usage_id,
            "subscriber_id": self.subscriber_id,
            "service_type": self.service_type,
            "quantity": self.quantity,
            "unit": self.unit,
            "occurred_at": self.occurred_at,
            "status": self.status,
            "tariff_code": self.tariff_code,
            "correlation_id": self.correlation_id,
        }
