"""My product model — RentBasket's own products for margin calculation."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON
from app.database import Base


class MyProduct(Base):
    __tablename__ = "my_products"

    id = Column(Integer, primary_key=True, index=True)
    product_name = Column(String(300), nullable=False, index=True)
    category = Column(String(100), nullable=True)
    current_surface_price = Column(Float, nullable=True)
    current_checkout_price = Column(Float, nullable=True)
    cost_base = Column(Float, nullable=True)  # RentBasket's cost
    target_margin_pct = Column(Float, nullable=True)
    hidden_fees_charged = Column(Float, default=0)  # insurance, delivery, etc.
    competitor_matches = Column(JSON, nullable=True)  # [{competitor_id, product_name, confidence}]
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<MyProduct {self.product_name}>"
