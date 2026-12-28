from subscribers.extensions import db

ALLOWED_STATUSES = ("active", "suspended", "closed")


class Subscriber(db.Model):
    __tablename__ = "subscribers"

    id = db.Column(db.Integer, primary_key=True)
    subscriber_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    subscriber_reference = db.Column(db.String(64), nullable=False)
    tariff_code = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(16), nullable=False, default="active")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "subscriber_id": self.id,
            "subscriber_number": self.subscriber_number,
            "subscriber_reference": self.subscriber_reference,
            "tariff_code": self.tariff_code,
            "status": self.status,
        }
