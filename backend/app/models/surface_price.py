"""Surface price model — listed/advertised prices scraped from product pages."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from app.database import Base


class SurfacePrice(Base):
    __tablename__ = "surface_prices"

    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False, index=True)
    product_name = Column(String(300), nullable=False, index=True)
    product_url = Column(String(500), nullable=True)
    category = Column(String(100), nullable=True)  # sofa, bed, table, etc.
    listed_price = Column(Float, nullable=False)  # ₹/month as advertised
    rental_duration_months = Column(Integer, nullable=True)
    city = Column(String(50), default="Delhi")
    scraped_at = Column(DateTime, default=datetime.utcnow, index=True)
    scrape_status = Column(String(20), default="success")  # success, failed, partial

    def __repr__(self):
        return f"<SurfacePrice {self.product_name} ₹{self.listed_price}/mo>"
