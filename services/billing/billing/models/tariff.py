from billing.extensions import db


class Tariff(db.Model):
    __tablename__ = "tariffs"

    code = db.Column(db.String(64), primary_key=True)
    voice_price_per_minute_minor = db.Column(db.Integer, nullable=False)
    data_price_per_mb_minor = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(8), nullable=False, default="RUB")

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "voice_price_per_minute_minor": self.voice_price_per_minute_minor,
            "data_price_per_mb_minor": self.data_price_per_mb_minor,
            "currency": self.currency,
        }
