"""Alert model — price change notifications."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from app.database import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(50), nullable=False)  # price_drop, price_spike, checkout_gap, duration_trap, hidden_fee
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=True)
    product_name = Column(String(300), nullable=True)
    rental_duration_months = Column(Integer, nullable=True)
    delta_pct = Column(Float, nullable=True)
    price_type = Column(String(20), default="surface")  # surface or checkout
    message = Column(String(1000), nullable=False)
    channel = Column(String(20), default="dashboard")  # dashboard, email, sms, slack
    sent_at = Column(DateTime, default=datetime.utcnow)
    dismissed_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Alert {self.alert_type}: {self.message[:50]}>"
