"""Price change model — tracks surface and checkout price movements."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from app.database import Base


class PriceChange(Base):
    __tablename__ = "price_changes"

    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False, index=True)
    product_name = Column(String(300), nullable=False, index=True)
    rental_duration_months = Column(Integer, nullable=True)
    change_type = Column(String(20), nullable=False)  # "surface" or "checkout"
    old_value = Column(Float, nullable=False)
    new_value = Column(Float, nullable=False)
    delta_pct = Column(Float, nullable=False)  # percentage change
    detected_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<PriceChange {self.product_name} {self.delta_pct:+.1f}%>"
