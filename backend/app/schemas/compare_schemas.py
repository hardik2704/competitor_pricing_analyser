"""Pydantic schemas for Compare endpoints."""

from typing import Optional
from pydantic import BaseModel


class CompareProductOption(BaseModel):
    """One product in the dropdown list."""
    id: int
    label: str
    category: str
    trackable: bool
    rentbasket_prices: dict[int, int]  # {3: 1764, 6: 1511, 9: 1385, 12: 1259}


class DurationOption(BaseModel):
    value: int
    label: str


class CompareDropdownResponse(BaseModel):
    products: list[CompareProductOption]
    durations: list[DurationOption]


class CompareRunRequest(BaseModel):
    product_id: int
    duration_months: int
    city: str = "Delhi"


class CompetitorPriceResponse(BaseModel):
    competitor_slug: str
    competitor_name: str
    duration_months: int
    surface_price: Optional[float] = None
    surface_price_label: Optional[str] = None
    base_monthly_rent: Optional[float] = None
    gst_amount: Optional[float] = None
    gst_pct: Optional[float] = None
    insurance_fee: Optional[float] = None
    security_deposit: Optional[float] = None
    delivery_fee: Optional[float] = None
    other_fees: list[dict] = []
    total_first_month: Optional[float] = None
    total_monthly_ongoing: Optional[float] = None
    total_contract_value: Optional[float] = None
    matched_product_name: Optional[str] = None
    match_confidence: float = 0.0
    is_exact_match: bool = False
    match_notes: Optional[str] = None
    source_url: Optional[str] = None
    is_checkout_verified: bool = False
    is_product_available: bool = True
    error: Optional[str] = None


class RentBasketPriceResponse(BaseModel):
    product_id: int
    product_name: str
    duration_months: int
    monthly_price: int
    estimated_total: int


class CompareResultResponse(BaseModel):
    comparison_id: str
    product_id: int
    product_name: str
    duration_months: int
    rentbasket: RentBasketPriceResponse
    competitors: list[CompetitorPriceResponse]
    ai_analysis: Optional[dict] = None
    created_at: str


# ── Checkout / Cart Compare Schemas ───────────────────────────

class CartItem(BaseModel):
    product_id: int
    duration_months: int = 12

class CheckoutRunRequest(BaseModel):
    product_id: int
    duration_months: int = 12
    city: str = "Delhi"

class CartCompareRequest(BaseModel):
    items: list[CartItem]
    city: str = "Delhi"

class BillingBreakdownResponse(BaseModel):
    competitor_slug: str
    competitor_name: str
    product_name: str
    matched_product_name: Optional[str] = None
    duration_months: int = 12
    base_monthly_rent: Optional[float] = None
    gst_pct: float = 18.0
    gst_amount: Optional[float] = None
    insurance_fee: Optional[float] = None
    security_deposit: Optional[float] = None
    refundable_deposit: Optional[float] = None
    delivery_fee: Optional[float] = None
    installation_fee: Optional[float] = None
    platform_fee: Optional[float] = None
    other_fees: list[dict] = []
    first_month_total: Optional[float] = None
    monthly_ongoing: Optional[float] = None
    total_contract_value: Optional[float] = None
    source_url: Optional[str] = None
    checkout_url: Optional[str] = None
    is_checkout_verified: bool = False
    cart_cleared: bool = False
    match_confidence: float = 0.0
    error: Optional[str] = None

