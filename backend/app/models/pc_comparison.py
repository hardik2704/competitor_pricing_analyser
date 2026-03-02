"""Comparison models — price results, snapshots, and junction table."""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, JSON,
    ForeignKey,
)
from app.database import Base


class PCPriceResult(Base):
    """One row per successful competitor scrape — immutable historical record."""
    __tablename__ = "pc_price_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("pc_products.id"), nullable=False, index=True)
    competitor_slug = Column(String(50), nullable=False, index=True)
    duration_months = Column(Integer, nullable=False, index=True)

    # Surface (listed) price
    surface_price = Column(Float, nullable=True)
    surface_price_label = Column(String(100), nullable=True)

    # Checkout breakdown
    base_monthly_rent = Column(Float, nullable=True)
    gst_amount = Column(Float, nullable=True)
    gst_pct = Column(Float, nullable=True)
    insurance_fee = Column(Float, nullable=True)
    security_deposit = Column(Float, nullable=True)
    delivery_fee = Column(Float, nullable=True)
    other_fees_json = Column(JSON, nullable=True)

    # Derived totals
    total_first_month = Column(Float, nullable=True)
    total_monthly_ongoing = Column(Float, nullable=True)
    total_contract_value = Column(Float, nullable=True)

    # Match quality
    matched_product_name = Column(String(500), nullable=True)
    match_confidence = Column(Float, default=0.0)
    is_exact_match = Column(Boolean, default=False)
    match_notes = Column(Text, nullable=True)

    # Source & evidence
    source_url = Column(Text, nullable=True)
    checkout_url = Column(Text, nullable=True)
    raw_extraction_json = Column(JSON, nullable=True)

    # Flags
    is_checkout_verified = Column(Boolean, default=False)
    is_product_available = Column(Boolean, default=True)
    extraction_confidence = Column(Float, nullable=True)

    scraped_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<PCPriceResult {self.competitor_slug} pid={self.product_id}>"


class PCComparisonSnapshot(Base):
    """One row per user-triggered Compare action — groups competitor results + AI analysis."""
    __tablename__ = "pc_comparison_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    comparison_uuid = Column(String(36), nullable=False, unique=True, index=True)
    product_id = Column(Integer, ForeignKey("pc_products.id"), nullable=False, index=True)
    duration_months = Column(Integer, nullable=False)

    # RentBasket's own price at time of comparison
    rentbasket_surface_price = Column(Float, nullable=False)
    rentbasket_monthly_total = Column(Float, nullable=True)

    # GPT-4 analysis
    ai_analysis_json = Column(JSON, nullable=True)
    ai_immediate_action = Column(Boolean, default=False)
    ai_action_text = Column(Text, nullable=True)
    ai_recommendation = Column(Text, nullable=True)
    ai_winner = Column(String(50), nullable=True)
    ai_rentbasket_rank = Column(Integer, nullable=True)

    triggered_by = Column(String(50), default="user")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<PCSnapshot {self.comparison_uuid[:8]} pid={self.product_id}>"


class PCSnapshotResult(Base):
    """Junction table linking snapshot → price results."""
    __tablename__ = "pc_snapshot_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_id = Column(Integer, ForeignKey("pc_comparison_snapshots.id"), nullable=False)
    result_id = Column(Integer, ForeignKey("pc_price_results.id"), nullable=False)
