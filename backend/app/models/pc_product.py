"""PCProduct model — RentBasket products eligible for competitor comparison."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from app.database import Base


class PCProduct(Base):
    __tablename__ = "pc_products"

    id = Column(Integer, primary_key=True)  # RentBasket product id
    name = Column(String(300), nullable=False)
    category = Column(String(100), nullable=False)
    is_trackable = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<PCProduct {self.id}: {self.name}>"
