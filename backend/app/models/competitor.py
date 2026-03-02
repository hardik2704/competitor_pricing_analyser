"""Competitor model — registered competitors to track."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from app.database import Base


class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    url = Column(String(500), nullable=False)
    platform = Column(String(50), default="web")  # web, app, both
    frequency_mins = Column(Integer, default=60)
    duration_plans = Column(JSON, default=[3, 6, 12, 24])  # months to track
    checkout_start_url = Column(String(500), nullable=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Competitor {self.name}>"
