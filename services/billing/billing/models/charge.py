from billing.extensions import db


class Charge(db.Model):
    __tablename__ = "charges"

    charge_id = db.Column(db.Integer, primary_key=True)
    usage_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    subscriber_id = db.Column(db.Integer, nullable=False, index=True)
    service_type = db.Column(db.String(16), nullable=False)
    billed_units = db.Column(db.Integer, nullable=False)
    amount_minor = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(8), nullable=False)
    event_id = db.Column(db.String(64), nullable=False)

    def to_dict(self) -> dict:
        return {
            "charge_id": self.charge_id,
            "usage_id": self.usage_id,
            "subscriber_id": self.subscriber_id,
            "service_type": self.service_type,
            "billed_units": self.billed_units,
            "amount_minor": self.amount_minor,
            "currency": self.currency,
        }
