"""Pydantic schemas for Competitor endpoints."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, HttpUrl


class CompetitorCreate(BaseModel):
    name: str
    url: str
    platform: str = "web"
    frequency_mins: int = 60
    duration_plans: list[int] = [3, 6, 12, 24]
    checkout_start_url: Optional[str] = None


class CompetitorUpdate(BaseModel):
    name: Optional[str] = None
    url: Optional[str] = None
    platform: Optional[str] = None
    frequency_mins: Optional[int] = None
    duration_plans: Optional[list[int]] = None
    checkout_start_url: Optional[str] = None
    active: Optional[bool] = None


class CompetitorResponse(BaseModel):
    id: int
    name: str
    url: str
    platform: str
    frequency_mins: int
    duration_plans: list[int]
    checkout_start_url: Optional[str]
    active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SurfacePriceCreate(BaseModel):
    competitor_id: int
    product_name: str
    product_url: Optional[str] = None
    category: Optional[str] = None
    listed_price: float
    rental_duration_months: Optional[int] = None
    city: str = "Delhi"


class SurfacePriceResponse(BaseModel):
    id: int
    competitor_id: int
    product_name: str
    product_url: Optional[str]
    category: Optional[str]
    listed_price: float
    rental_duration_months: Optional[int]
    city: str
    scraped_at: datetime
    scrape_status: str

    class Config:
        from_attributes = True


class CheckoutSnapshotResponse(BaseModel):
    id: int
    competitor_id: int
    product_name: str
    rental_duration_months: int
    base_price: Optional[float]
    gst_amount: Optional[float]
    gst_pct_confirmed: Optional[float]
    insurance_fee: Optional[float]
    security_deposit: Optional[float]
    delivery_fee: Optional[float]
    other_fees: Optional[list]
    total_first_month: Optional[float]
    total_monthly_ongoing: Optional[float]
    total_contract_value: Optional[float]
    checkout_url: Optional[str]
    screenshot_url: Optional[str]
    extracted_at: datetime
    is_verified: bool
    extraction_confidence: Optional[float]

    class Config:
        from_attributes = True


class PriceChangeResponse(BaseModel):
    id: int
    competitor_id: int
    product_name: str
    rental_duration_months: Optional[int]
    change_type: str
    old_value: float
    new_value: float
    delta_pct: float
    detected_at: datetime

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    id: int
    alert_type: str
    competitor_id: Optional[int]
    product_name: Optional[str]
    rental_duration_months: Optional[int]
    delta_pct: Optional[float]
    price_type: str
    message: str
    channel: str
    sent_at: datetime
    dismissed_at: Optional[datetime]

    class Config:
        from_attributes = True


# Dashboard aggregate schemas
class CompetitorCardData(BaseModel):
    """Data for a single competitor card on the dashboard."""
    competitor: CompetitorResponse
    product_count: int = 0
    avg_surface_price: Optional[float] = None
    min_surface_price: Optional[float] = None
    max_surface_price: Optional[float] = None
    avg_checkout_price: Optional[float] = None
    checkout_gap_pct: Optional[float] = None  # (checkout - surface) / surface * 100
    last_scraped: Optional[datetime] = None
    latest_prices: list[SurfacePriceResponse] = []


class DashboardKPIs(BaseModel):
    """Top-level KPIs for the dashboard."""
    total_competitors: int = 0
    total_products_tracked: int = 0
    cheapest_surface_price: Optional[float] = None
    cheapest_competitor: Optional[str] = None
    avg_price_across_market: Optional[float] = None
    total_price_changes_today: int = 0
    active_alerts: int = 0
