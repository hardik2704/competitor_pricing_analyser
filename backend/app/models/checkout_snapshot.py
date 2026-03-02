"""Checkout snapshot model — verified prices extracted from checkout flows."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, JSON, ForeignKey
from app.database import Base


class CheckoutSnapshot(Base):
    __tablename__ = "checkout_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False, index=True)
    product_name = Column(String(300), nullable=False, index=True)
    rental_duration_months = Column(Integer, nullable=False, index=True)

    # Price breakdown (from PRD §2.2 extraction schema)
    base_price = Column(Float, nullable=True)         # Monthly rent as listed
    gst_amount = Column(Float, nullable=True)          # GST line item
    gst_pct_confirmed = Column(Float, nullable=True)   # Actual GST % charged
    insurance_fee = Column(Float, nullable=True)        # Damage protection
    security_deposit = Column(Float, nullable=True)     # Upfront refundable
    delivery_fee = Column(Float, nullable=True)         # One-time setup
    other_fees = Column(JSON, nullable=True)            # [{label, amount}]

    # Computed totals
    total_first_month = Column(Float, nullable=True)    # Month 1 all-in
    total_monthly_ongoing = Column(Float, nullable=True) # Recurring monthly
    total_contract_value = Column(Float, nullable=True) # Full contract cost

    # Metadata
    checkout_url = Column(String(500), nullable=True)
    screenshot_url = Column(String(500), nullable=True)  # S3 or local path
    extracted_at = Column(DateTime, default=datetime.utcnow, index=True)
    is_verified = Column(Boolean, default=False)
    extraction_confidence = Column(Float, nullable=True)  # 0–1

    def __repr__(self):
        return f"<CheckoutSnapshot {self.product_name} {self.rental_duration_months}mo ₹{self.total_monthly_ongoing}/mo>"
