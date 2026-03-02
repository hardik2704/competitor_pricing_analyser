"""
compare_product.py
==================
The "Compare This Product" feature for Antigravity / PriceWatch.

This module adds ONE self-contained feature to Phase 1:
    - A product dropdown built from RentBasket's catalogue
    - A duration selector (3 / 6 / 9 / 12 months)
    - Scraping of the chosen product across 4 competitors
    - GPT-4 analysis comparing all prices apples-to-apples
    - Results stored in the pc_* database tables (see pc_schema.sql)

INTEGRATION CONTRACT (does NOT touch Phase 1 code):
    - Reads from  : products.py  (id_to_name, id_to_price, calculate_rent)
    - Reads from  : competitor_synonyms.py  (COMPETITOR_SYNONYMS, DURATION_LABEL_MAP)
    - Writes to   : PostgreSQL pc_* tables  (pc_schema.sql)
    - Queues via  : Celery / Redis  (same broker Phase 1 already uses)
    - Returns     : ComparisonResult dataclass  (safe to extend)

No existing Phase 1 files are modified.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional

import httpx                            # for OpenAI API call
from playwright.async_api import async_playwright, Page, Browser

# ── Internal imports ────────────────────────────────────────
from products import (
    id_to_name,
    id_to_price,
    calculate_rent,
    duration_dict,
)
from competitor_synonyms import (
    COMPETITOR_SYNONYMS,
    COMPETITOR_BASES,
    DURATION_LABEL_MAP,
    get_competitor_config,
    is_product_trackable,
)

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════
# SECTION 1 — PRODUCT DROPDOWN DATA
#   Call `get_dropdown_options()` to populate the frontend
#   dropdown. Returns a sorted list of (id, display_label).
# ════════════════════════════════════════════════════════════

DURATION_OPTIONS = [
    {"value": 3,  "label": "3 Months"},
    {"value": 6,  "label": "6 Months"},
    {"value": 9,  "label": "9 Months"},
    {"value": 12, "label": "12 Months"},
]


def get_dropdown_options() -> list[dict]:
    """
    Returns sorted product list for the <select> dropdown.
    Marks products with no competitor mapping as disabled.

    Returns:
        [
            {
                "id": 1042,
                "label": "3 Seater Fabric Sofa",
                "category": "sofa",
                "trackable": True,
                "rentbasket_prices": {3: 1259, 6: 1119, 9: 979, 12: 979}
            },
            ...
        ]
    """
    options = []
    for pid, name in sorted(id_to_name.items(), key=lambda x: x[1]):
        prices = {
            dur: calculate_rent(pid, dur, "months")
            for dur in [3, 6, 9, 12]
        }
        options.append({
            "id": pid,
            "label": name,
            "category": _infer_category(name),
            "trackable": is_product_trackable(pid),
            "rentbasket_prices": prices,
        })
    return options


def _infer_category(name: str) -> str:
    """Lightweight category inference for dropdown grouping."""
    name_l = name.lower()
    if "sofa" in name_l or "puffy" in name_l:      return "Sofa"
    if "bed" in name_l:                              return "Bed"
    if "mattress" in name_l:                         return "Mattress"
    if "fridge" in name_l or "refrigerator" in name_l: return "Fridge"
    if "washing" in name_l:                          return "Washing Machine"
    if "ac" in name_l or "air conditioner" in name_l: return "AC"
    if "tv" in name_l or "led" in name_l:            return "TV"
    if "geyser" in name_l or "water heater" in name_l: return "Geyser"
    if "inverter" in name_l:                          return "Inverter"
    if "dining" in name_l:                            return "Dining Table"
    if "study table" in name_l or "desk" in name_l:  return "Study Table"
    if "chair" in name_l:                             return "Chair"
    if "table" in name_l:                             return "Table"
    if "mattress" in name_l:                          return "Mattress"
    if "purifier" in name_l or " ro" in name_l:       return "Water Purifier"
    if "microwave" in name_l:                         return "Microwave"
    if "chimney" in name_l:                           return "Chimney"
    if "gas stove" in name_l or "burner" in name_l:   return "Gas Stove"
    if "shelf" in name_l or "rack" in name_l:         return "Storage"
    if "dressing" in name_l:                          return "Dressing Table"
    return "Other"


# ════════════════════════════════════════════════════════════
# SECTION 2 — DATA MODELS
# ════════════════════════════════════════════════════════════

@dataclass
class CompetitorPriceRecord:
    """Price data extracted for one competitor for a given product+duration."""
    competitor_slug: str
    competitor_name: str
    duration_months: int

    # Surface (listed) price
    surface_price: Optional[float] = None
    surface_price_label: Optional[str] = None

    # Checkout breakdown (all None if checkout not reached)
    base_monthly_rent: Optional[float] = None
    gst_amount: Optional[float] = None
    gst_pct: Optional[float] = None
    insurance_fee: Optional[float] = None
    security_deposit: Optional[float] = None
    delivery_fee: Optional[float] = None
    other_fees: list[dict] = field(default_factory=list)

    # Derived
    total_first_month: Optional[float] = None
    total_monthly_ongoing: Optional[float] = None
    total_contract_value: Optional[float] = None

    # Match quality
    matched_product_name: Optional[str] = None
    match_confidence: float = 0.0
    is_exact_match: bool = False
    match_notes: Optional[str] = None

    # Meta
    source_url: Optional[str] = None
    checkout_url: Optional[str] = None
    is_checkout_verified: bool = False
    is_product_available: bool = True
    extraction_confidence: float = 0.0
    raw_json: Optional[dict] = None
    scraped_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    error: Optional[str] = None   # set if scrape failed


@dataclass
class RentBasketPrice:
    """RentBasket's own price for the selected product + duration."""
    product_id: int
    product_name: str
    duration_months: int
    monthly_price: int           # from calculate_rent()
    estimated_total: int         # monthly_price × duration_months


@dataclass
class ComparisonResult:
    """Full output of one Compare action."""
    comparison_id: str
    product_id: int
    product_name: str
    duration_months: int
    rentbasket: RentBasketPrice
    competitors: list[CompetitorPriceRecord]
    ai_analysis: Optional[dict] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Convenience
    @property
    def all_monthly_totals(self) -> dict[str, Optional[float]]:
        """Dict of competitor_slug → checkout monthly total (or None)."""
        out = {"rentbasket": float(self.rentbasket.monthly_price)}
        for c in self.competitors:
            out[c.competitor_slug] = c.total_monthly_ongoing
        return out

    @property
    def cheapest_slug(self) -> str:
        """Slug of competitor with lowest checkout monthly total."""
        totals = {k: v for k, v in self.all_monthly_totals.items() if v is not None}
        return min(totals, key=totals.get)

    @property
    def rentbasket_rank(self) -> int:
        """1 = cheapest, 5 = most expensive."""
        totals = sorted(
            [(k, v) for k, v in self.all_monthly_totals.items() if v is not None],
            key=lambda x: x[1]
        )
        for rank, (slug, _) in enumerate(totals, 1):
            if slug == "rentbasket":
                return rank
        return -1


# ════════════════════════════════════════════════════════════
# SECTION 3 — SCRAPER (Playwright + browser-use style agent)
# ════════════════════════════════════════════════════════════

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# Which LLM to use for scraping agent reasoning
# "anthropic" uses Claude claude-sonnet-4-20250514 (recommended — cheaper + faster for extraction)
# "openai"    uses GPT-4o
SCRAPER_LLM = os.environ.get("SCRAPER_LLM", "anthropic")


# ── Stealth headers (mimic a real Chrome on Android India) ──
STEALTH_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xhtml+xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Sec-Ch-Ua-Mobile": "?1",
    "Sec-Ch-Ua-Platform": "\"Android\"",
}


async def scrape_competitor_product(
    product_id: int,
    competitor_slug: str,
    duration_months: int,
    browser: Browser,
) -> CompetitorPriceRecord:
    """
    Use Playwright (+ LLM vision/text extraction) to navigate the competitor
    site, find the equivalent product, select the correct rental duration,
    and extract the full price breakdown.

    This is the browser-use-style agent loop:
        observe page → decide action → execute → repeat → extract
    """
    config = get_competitor_config(product_id, competitor_slug)
    comp_name = {"rentomojo": "RentoMojo", "furlenco": "Furlenco",
                 "rentickle": "Rentickle", "cityfurnish": "CityFurnish"}.get(competitor_slug, competitor_slug)

    record = CompetitorPriceRecord(
        competitor_slug=competitor_slug,
        competitor_name=comp_name,
        duration_months=duration_months,
    )

    if not config:
        record.is_product_available = False
        record.error = "No competitor mapping defined for this product"
        return record

    if config["min_match_score"] < 0.70:
        record.match_notes = f"Low confidence mapping (min={config['min_match_score']}). Results may not be equivalent."

    base_url  = COMPETITOR_BASES[competitor_slug]
    dur_label = DURATION_LABEL_MAP[competitor_slug].get(duration_months, str(duration_months))
    search_q  = config["search_query"]

    context = await browser.new_context(
        viewport={"width": 390, "height": 844},   # iPhone 14 Pro
        extra_http_headers=STEALTH_HEADERS,
        locale="en-IN",
        timezone_id="Asia/Kolkata",
    )
    page = await context.new_page()

    try:
        # ── Step 1: Land on competitor homepage or direct URL ──
        start_url = base_url
        if config.get("url_slug"):
            start_url = base_url + config["url_slug"]
        await page.goto(start_url, wait_until="domcontentloaded", timeout=30_000)
        await page.wait_for_timeout(1500)   # let lazy-loads settle

        # ── Step 2: Search for product ──
        page_text_before_search = await page.inner_text("body")
        search_action = await _llm_decide_search_action(
            page_text=page_text_before_search,
            competitor=competitor_slug,
            search_query=search_q,
        )
        if search_action.get("use_search_box"):
            try:
                selector = search_action.get("selector", "[placeholder*='Search'], [aria-label*='search'], input[type='search']")
                await page.click(selector, timeout=5000)
                await page.type(selector, search_q, delay=60)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(2000)
            except Exception:
                # Fallback: navigate directly if search fails
                await page.goto(base_url + config.get("url_slug", ""), timeout=20_000)
                await page.wait_for_timeout(1500)

        # ── Step 3: Find & click the right product on results page ──
        page_html   = await page.content()
        page_text   = await page.inner_text("body")
        record.source_url = page.url

        product_action = await _llm_find_product(
            page_text=page_text[:6000],
            product_name=id_to_name[product_id],
            search_query=search_q,
            competitor=competitor_slug,
            filters=config.get("filters", {}),
        )

        if not product_action.get("found"):
            record.is_product_available = False
            record.error = product_action.get("reason", "Product not found on competitor site")
            record.match_confidence = 0.0
            return record

        record.matched_product_name = product_action.get("product_title")
        record.match_confidence     = product_action.get("confidence", 0.7)
        record.is_exact_match       = product_action.get("is_exact_match", False)
        record.match_notes          = product_action.get("match_notes")

        # Navigate to product page
        product_url = product_action.get("url")
        if product_url:
            await page.goto(product_url, wait_until="domcontentloaded", timeout=20_000)
            await page.wait_for_timeout(2000)
            record.source_url = product_url

        # ── Step 4: Select duration ──
        duration_page_text = await page.inner_text("body")
        dur_action = await _llm_select_duration(
            page_text=duration_page_text[:4000],
            duration_months=duration_months,
            duration_label=dur_label,
            competitor=competitor_slug,
        )
        if dur_action.get("selector"):
            try:
                await page.click(dur_action["selector"], timeout=5000)
                await page.wait_for_timeout(1000)
            except Exception:
                logger.warning(f"[{competitor_slug}] Duration selector click failed: {dur_action.get('selector')}")

        # ── Step 5: Extract surface (listed) price ──
        after_dur_text = await page.inner_text("body")
        surface = await _llm_extract_surface_price(
            page_text=after_dur_text[:3000],
            competitor=competitor_slug,
        )
        record.surface_price       = surface.get("price")
        record.surface_price_label = surface.get("label")

        # ── Step 6: Proceed to checkout ──
        checkout_action = await _llm_find_checkout_button(
            page_text=after_dur_text[:3000],
            competitor=competitor_slug,
        )
        if checkout_action.get("selector"):
            try:
                await page.click(checkout_action["selector"], timeout=5000)
                await page.wait_for_timeout(2500)
                record.checkout_url = page.url
            except Exception:
                logger.warning(f"[{competitor_slug}] Checkout button click failed")

        # ── Step 7: Extract full checkout breakdown ──
        checkout_text = await page.inner_text("body")
        checkout_data = await _llm_extract_checkout_prices(
            page_text=checkout_text[:5000],
            product_name=id_to_name[product_id],
            competitor=competitor_slug,
            duration_months=duration_months,
        )

        # Populate record from extraction
        record.base_monthly_rent    = checkout_data.get("base_monthly_rent")
        record.gst_amount           = checkout_data.get("gst_amount")
        record.gst_pct              = checkout_data.get("gst_pct", 18.0)
        record.insurance_fee        = checkout_data.get("insurance_fee", 0.0)
        record.security_deposit     = checkout_data.get("security_deposit", 0.0)
        record.delivery_fee         = checkout_data.get("delivery_fee", 0.0)
        record.other_fees           = checkout_data.get("other_fees", [])
        record.total_first_month    = checkout_data.get("total_first_month")
        record.total_monthly_ongoing = checkout_data.get("total_monthly_ongoing")
        record.total_contract_value = checkout_data.get("total_contract_value")
        record.extraction_confidence = checkout_data.get("confidence", 0.0)
        record.is_checkout_verified = checkout_data.get("checkout_reached", False)
        record.raw_json             = checkout_data

        # Fallback: derive totals if LLM couldn't reach checkout
        if not record.total_monthly_ongoing and record.surface_price:
            gst = record.surface_price * 0.18
            record.total_monthly_ongoing = round(record.surface_price + gst, 2)
            record.gst_amount = round(gst, 2)
            record.is_checkout_verified = False
            logger.info(f"[{competitor_slug}] Checkout not reached. Using surface+GST estimate.")

        if record.total_monthly_ongoing and not record.total_contract_value:
            record.total_contract_value = round(
                record.total_monthly_ongoing * duration_months + (record.security_deposit or 0), 2
            )

    except Exception as exc:
        logger.error(f"[{competitor_slug}] Scrape failed: {exc}", exc_info=True)
        record.error = str(exc)
        record.is_product_available = False

    finally:
        await context.close()

    return record


# ════════════════════════════════════════════════════════════
# SECTION 4 — LLM AGENT PROMPTS
#   These are the exact prompts sent to Claude / GPT-4 at each
#   step of the browser agent loop.
# ════════════════════════════════════════════════════════════

async def _llm_decide_search_action(page_text: str, competitor: str, search_query: str) -> dict:
    """
    Decide whether to use a search box or navigate directly.

    PROMPT SENT TO LLM:
    """
    prompt = f"""You are a web navigation agent on {competitor}'s website.
Page content (first 2000 chars):
{page_text[:2000]}

Task: Find the search box to search for: "{search_query}"

Return JSON only, no markdown:
{{
  "use_search_box": true/false,
  "selector": "CSS selector for the search input, or null",
  "confidence": 0.0-1.0,
  "reasoning": "one sentence"
}}

Rules:
- If you see a search bar or search icon, use_search_box = true
- Provide the most specific CSS selector you can: prefer [placeholder*='Search'] or [aria-label*='search']
- If no search box is visible and the URL slug is already a category page, use_search_box = false
"""
    return await _call_llm_json(prompt)


async def _llm_find_product(
    page_text: str, product_name: str, search_query: str,
    competitor: str, filters: dict
) -> dict:
    """
    From a search results page, identify the best matching product.

    PROMPT SENT TO LLM:
    """
    filter_str = ", ".join(f"{k}={v}" for k, v in filters.items()) if filters else "none"
    prompt = f"""You are a product matching agent on {competitor}'s website.

RentBasket product to match: "{product_name}"
Search query used: "{search_query}"
Required filters: {filter_str}

Page content (search results):
{page_text}

Your job: Find the CLOSEST equivalent product to "{product_name}" on this page.
Key matching rules:
- Match on SIZE (e.g. 32", 43", King/Queen, 1.5 ton, 190L) — size must match exactly
- Match on TYPE (e.g. split/window AC, fully/semi automatic washing machine, single/double door fridge)
- Do NOT match a 3-seater sofa to a 2-seater sofa
- Do NOT match a 32" TV to a 43" TV
- If no close match exists, set found=false

Return JSON only, no markdown:
{{
  "found": true/false,
  "product_title": "exact product title as shown on site",
  "url": "full URL to product detail page, or null",
  "is_exact_match": true/false,
  "confidence": 0.00-1.00,
  "match_notes": "e.g. 'Closest available is 5-seater; RentBasket product is 4-seater' or null",
  "reason": "why this was selected or why not found"
}}
"""
    return await _call_llm_json(prompt)


async def _llm_select_duration(
    page_text: str, duration_months: int,
    duration_label: str, competitor: str
) -> dict:
    """
    Find and click the rental duration selector.

    PROMPT SENT TO LLM:
    """
    prompt = f"""You are a web interaction agent on {competitor}'s product page.
Target rental duration: {duration_months} months (shown on site as: "{duration_label}")

Page content:
{page_text}

Find the element that selects the {duration_months}-month rental plan.
Common patterns:
- Tab buttons labeled "3 Months", "6M", "12 Months" etc.
- A dropdown with month options
- Radio buttons for rental period

Return JSON only, no markdown:
{{
  "found": true/false,
  "selector": "CSS selector to click the {duration_months}-month option, or null",
  "element_text": "text of the element you would click",
  "confidence": 0.00-1.00
}}

If duration selector is not found (product might only have one plan), return found=false.
"""
    return await _call_llm_json(prompt)


async def _llm_extract_surface_price(page_text: str, competitor: str) -> dict:
    """
    Extract the listed (surface) price from the product page.

    PROMPT SENT TO LLM:
    """
    prompt = f"""You are a price extraction agent on {competitor}'s product page.

Page content:
{page_text}

Extract the LISTED monthly rent price (the price shown on the product page BEFORE any checkout).
This is the "starting from" or "per month" price shown prominently.
Do NOT include GST, security deposit, or any fees — just the base listed monthly rent.

Return JSON only, no markdown:
{{
  "price": 1299.00,        // float, in INR, or null if not found
  "label": "₹1,299/month", // raw price string from page
  "confidence": 0.00-1.00
}}
"""
    return await _call_llm_json(prompt)


async def _llm_find_checkout_button(page_text: str, competitor: str) -> dict:
    """
    Find the 'Add to Cart' / 'Rent Now' / 'Proceed' button.

    PROMPT SENT TO LLM:
    """
    prompt = f"""You are a web interaction agent on {competitor}'s product page.

Page content:
{page_text}

Find the button/link that takes the user toward checkout (cart, order summary, billing).
Common labels: "Rent Now", "Add to Cart", "Get it on Rent", "Proceed", "Book Now", "Add"

IMPORTANT: Do NOT click "Pay Now", "Complete Payment", or anything that charges a card.
We only want to reach the ORDER SUMMARY / BILLING BREAKDOWN page.

Return JSON only, no markdown:
{{
  "found": true/false,
  "selector": "CSS selector for the button, or null",
  "button_text": "text of the button",
  "confidence": 0.00-1.00
}}
"""
    return await _call_llm_json(prompt)


async def _llm_extract_checkout_prices(
    page_text: str, product_name: str,
    competitor: str, duration_months: int
) -> dict:
    """
    Extract the FULL price breakdown from the checkout/cart/order summary page.
    This is the most important extraction — it captures ALL hidden costs.

    PROMPT SENT TO LLM:
    """
    prompt = f"""You are a pricing extraction specialist. You are on the ORDER SUMMARY or CART page of {competitor}.

Product: {product_name}
Rental Duration: {duration_months} months

Page content:
{page_text}

Extract every cost component visible on this page. Be thorough — furniture rental sites
often add GST, insurance, security deposit, delivery fee, and other charges here.

Return JSON only, no markdown:
{{
  "checkout_reached": true/false,
  "base_monthly_rent": 1299.00,      // the base rent per month (before GST/fees)
  "gst_amount": 233.82,              // GST amount per month (18% typical), or 0
  "gst_pct": 18.0,                   // actual GST % charged
  "insurance_fee": 99.00,            // damage protection / insurance per month, or 0
  "security_deposit": 2598.00,       // one-time upfront deposit (NOT monthly), or 0
  "delivery_fee": 299.00,            // one-time delivery/setup charge, or 0
  "other_fees": [                    // any other line items
    {{"label": "Hygiene Kit", "amount": 49.00}}
  ],
  "total_first_month": 1929.82,      // ALL amounts due in month 1 (rent+deposit+fees+GST)
  "total_monthly_ongoing": 1630.00,  // recurring each month (rent+insurance+GST)
  "total_contract_value": 22158.00,  // total obligation over {duration_months} months
  "confidence": 0.00-1.00,           // your confidence in the extraction
  "notes": "optional notes about unusual fees or ambiguities"
}}

Rules:
- If you are NOT on a checkout/cart/order summary page, set checkout_reached=false and return nulls
- security_deposit is a ONE-TIME lump sum, not monthly
- total_contract_value = (total_monthly_ongoing × {duration_months}) + security_deposit
- total_first_month = total_monthly_ongoing + security_deposit + delivery_fee + one-time fees
- If a fee is not present, use 0.0 (not null)
- confidence: 0.9+ only if you can see all line items clearly labelled
"""
    return await _call_llm_json(prompt)


# ════════════════════════════════════════════════════════════
# SECTION 5 — GPT-4 COMPARISON ANALYSIS PROMPT
#   Sent AFTER all 4 competitors are scraped.
#   This is the final strategic analysis that surfaces to the
#   dashboard with specific recommendations for RentBasket.
# ════════════════════════════════════════════════════════════

async def run_gpt4_comparison_analysis(
    product_id: int,
    duration_months: int,
    rentbasket_price: int,
    competitor_records: list[CompetitorPriceRecord],
) -> dict:
    """
    The master comparison analysis prompt. Produces structured JSON
    that powers the dashboard's insight panel.

    FULL PROMPT (copy this into your OpenAI/Anthropic call):
    """
    product_name = id_to_name[product_id]

    # Build competitor price summary
    comp_summary_lines = []
    for r in competitor_records:
        if r.error or not r.is_product_available:
            comp_summary_lines.append(
                f"  - {r.competitor_name}: NOT AVAILABLE ({r.error or 'not listed'})"
            )
            continue
        lines = [f"  - {r.competitor_name}:"]
        if r.matched_product_name:
            lines.append(f"      Matched product: '{r.matched_product_name}' (confidence: {r.match_confidence:.0%})")
        if r.match_notes:
            lines.append(f"      Match note: {r.match_notes}")
        lines.append(f"      Listed price: ₹{r.surface_price}/mo" if r.surface_price else "      Listed price: unknown")
        lines.append(f"      Base rent: ₹{r.base_monthly_rent}/mo" if r.base_monthly_rent else "      Base rent: unknown")
        lines.append(f"      GST: ₹{r.gst_amount}/mo ({r.gst_pct}%)" if r.gst_amount else "      GST: not extracted")
        lines.append(f"      Insurance/protection: ₹{r.insurance_fee}/mo" if r.insurance_fee else "      Insurance: ₹0")
        lines.append(f"      Security deposit: ₹{r.security_deposit} (one-time)" if r.security_deposit else "      Security deposit: ₹0")
        lines.append(f"      Delivery fee: ₹{r.delivery_fee} (one-time)" if r.delivery_fee else "      Delivery fee: ₹0")
        if r.other_fees:
            for f_ in r.other_fees:
                lines.append(f"      Other fee: {f_.get('label')}: ₹{f_.get('amount')}")
        lines.append(f"      >> TRUE monthly ongoing: ₹{r.total_monthly_ongoing}/mo" if r.total_monthly_ongoing else "      >> TRUE monthly: estimated from surface + 18% GST")
        lines.append(f"      >> TRUE first-month cost: ₹{r.total_first_month}" if r.total_first_month else "")
        lines.append(f"      >> TRUE {duration_months}-month total: ₹{r.total_contract_value}" if r.total_contract_value else "")
        lines.append(f"      Checkout verified: {'YES' if r.is_checkout_verified else 'NO — surface price estimate only'}")
        comp_summary_lines.append("\n".join(l for l in lines if l))

    competitor_data = "\n\n".join(comp_summary_lines)

    rb_total = rentbasket_price * duration_months

    prompt = f"""You are a senior pricing strategist specialising in the Indian furniture and appliance rental market.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COMPARISON REQUEST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Product:          {product_name}
Rental Duration:  {duration_months} months
Market:           India (NCR/Delhi primary)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RENTBASKET (our company)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Listed monthly price: ₹{rentbasket_price}/mo
  {duration_months}-month total (no hidden fees): ₹{rb_total}
  Note: RentBasket does NOT charge insurance separately.
        Security deposit is typically 2x monthly rent.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COMPETITOR PRICES (checkout-verified where possible)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{competitor_data}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YOUR ANALYSIS TASK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Analyse this pricing comparison and return ONLY a JSON object (no markdown, no explanation outside JSON).

Important rules:
1. Compare ONLY checkout-verified prices (TRUE monthly ongoing cost) — NOT listed prices
2. If a competitor's checkout was not reached, note this and use their estimate cautiously
3. All INR figures as floats
4. Be specific and actionable — this data goes directly to RentBasket's pricing team

Return JSON:
{{
  "immediate_action_needed": true/false,
  "action_summary": "one sentence: what RentBasket should do TODAY",

  "rentbasket_position": {{
    "rank": 1,                     // 1=cheapest true cost, 5=most expensive
    "rank_label": "2nd cheapest",  // human-readable
    "true_monthly": {rentbasket_price},  // RentBasket's effective monthly (no hidden fees)
    "vs_cheapest_competitor": {{
      "slug": "cityfurnish",
      "their_true_monthly": 1520.00,
      "difference": -171.00,       // positive = RentBasket cheaper, negative = RentBasket more expensive
      "difference_pct": -11.3
    }},
    "hidden_fee_advantage": "RentBasket charges ₹X less in hidden fees vs market average of ₹Y",
    "deposit_comparison": "RentBasket deposit: ₹X vs market range ₹Y–₹Z"
  }},

  "competitor_ranking": [
    {{
      "rank": 1,
      "slug": "cityfurnish",
      "name": "CityFurnish",
      "listed_price": 1149.00,
      "true_monthly": 1520.00,
      "true_first_month": 4318.00,
      "true_contract_total": 18240.00,
      "hidden_fee_total_per_month": 371.00,
      "checkout_verified": true,
      "product_match_quality": "exact / close / approximate",
      "match_note": null
    }}
    // ... one entry per competitor
  ],

  "price_gap_analysis": {{
    "surface_vs_true_gaps": [
      {{
        "competitor": "Rentomojo",
        "listed": 1299.00,
        "true": 1740.00,
        "gap_amount": 441.00,
        "gap_pct": 33.9,
        "biggest_hidden_fee": "Security deposit amortised"
      }}
    ],
    "largest_gap_competitor": "rentomojo",
    "market_avg_hidden_fee_monthly": 380.00
  }},

  "rentbasket_recommendations": [
    {{
      "priority": "HIGH",
      "action": "Specific, actionable recommendation",
      "rationale": "Why this matters",
      "suggested_price": null        // or a specific ₹ figure if price change recommended
    }}
  ],

  "marketing_angles": [
    "RentBasket's ₹X listed price is the TRUE cost — competitors add ₹Y in hidden fees",
    "No insurance upsell at checkout — what you see is what you pay"
  ],

  "duration_insight": "Is {duration_months} months the sweet spot? Any competitor pricing anomaly at this duration?",

  "data_quality_note": "Brief note on which competitors had checkout-verified data vs estimates"
}}
"""

    response = await _call_llm_json(prompt, model="gpt-4-turbo-preview")
    return response


# ════════════════════════════════════════════════════════════
# SECTION 6 — LLM CALLER (OpenAI / Anthropic)
# ════════════════════════════════════════════════════════════

async def _call_llm_json(prompt: str, model: str = None) -> dict:
    """
    Call the configured LLM and parse JSON response.
    Falls back to empty dict on parse failure.
    """
    if model is None:
        model = "claude-sonnet-4-20250514" if SCRAPER_LLM == "anthropic" else "gpt-4-turbo-preview"

    try:
        if model.startswith("claude"):
            return await _call_anthropic(prompt, model)
        else:
            return await _call_openai(prompt, model)
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        return {}


async def _call_anthropic(prompt: str, model: str) -> dict:
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": 2048,
                "messages": [{"role": "user", "content": prompt}],
                "system": "You are a precise JSON-returning agent. Return ONLY valid JSON. No markdown fences, no explanation outside JSON.",
            },
        )
        resp.raise_for_status()
        text = resp.json()["content"][0]["text"].strip()
        return _safe_parse_json(text)


async def _call_openai(prompt: str, model: str) -> dict:
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
            json={
                "model": model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": "You are a precise JSON-returning agent. Return ONLY valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.1,
            },
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"].strip()
        return _safe_parse_json(text)


def _safe_parse_json(text: str) -> dict:
    """Strip markdown fences and parse JSON safely."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        logger.warning(f"JSON parse error: {e}. Raw: {text[:200]}")
        return {}


# ════════════════════════════════════════════════════════════
# SECTION 7 — ORCHESTRATOR
#   Main entry point. Called by:
#     - Celery task (scheduled / queue-based)
#     - FastAPI endpoint (user-triggered from dropdown)
# ════════════════════════════════════════════════════════════

async def run_product_comparison(
    product_id: int,
    duration_months: int,
    city: str = "Delhi",
) -> ComparisonResult:
    """
    Run the full comparison for one product + duration.
    Scrapes all 4 competitors in parallel, then runs GPT-4 analysis.

    Args:
        product_id:      RentBasket product id (from id_to_name)
        duration_months: 3, 6, 9, or 12
        city:            city for city-specific pricing (default Delhi)

    Returns:
        ComparisonResult with all competitor data + AI analysis
    """
    if product_id not in id_to_name:
        raise ValueError(f"Unknown product_id: {product_id}")

    if duration_months not in [3, 6, 9, 12]:
        raise ValueError(f"duration_months must be one of [3, 6, 9, 12], got {duration_months}")

    product_name    = id_to_name[product_id]
    rb_monthly      = calculate_rent(product_id, duration_months, "months")
    comparison_id   = str(uuid.uuid4())

    logger.info(f"[{comparison_id}] Starting comparison: {product_name} | {duration_months}mo | city={city}")

    competitors = ["rentomojo", "furlenco", "rentickle", "cityfurnish"]

    # ── Scrape all 4 competitors in parallel ──────────────────
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
        )
        tasks = [
            scrape_competitor_product(product_id, slug, duration_months, browser)
            for slug in competitors
        ]
        records: list[CompetitorPriceRecord] = await asyncio.gather(*tasks, return_exceptions=False)
        await browser.close()

    logger.info(f"[{comparison_id}] Scraping done. {sum(1 for r in records if not r.error)} / {len(records)} succeeded.")

    # ── GPT-4 Analysis ────────────────────────────────────────
    ai_analysis = await run_gpt4_comparison_analysis(
        product_id=product_id,
        duration_months=duration_months,
        rentbasket_price=rb_monthly,
        competitor_records=records,
    )

    # ── Build result ──────────────────────────────────────────
    result = ComparisonResult(
        comparison_id=comparison_id,
        product_id=product_id,
        product_name=product_name,
        duration_months=duration_months,
        rentbasket=RentBasketPrice(
            product_id=product_id,
            product_name=product_name,
            duration_months=duration_months,
            monthly_price=rb_monthly,
            estimated_total=rb_monthly * duration_months,
        ),
        competitors=records,
        ai_analysis=ai_analysis,
    )

    logger.info(f"[{comparison_id}] Complete. RentBasket rank: {result.rentbasket_rank} of {len(competitors)+1}")
    return result


# ════════════════════════════════════════════════════════════
# SECTION 8 — API ENDPOINT HANDLER
#   Drop this into your FastAPI router. No Phase 1 code changed.
# ════════════════════════════════════════════════════════════

# In your FastAPI app (app.py or router file):
#
#   from compare_product import run_product_comparison, get_dropdown_options, DURATION_OPTIONS
#
#   @app.get("/compare/products")
#   async def list_products():
#       """Products dropdown for the UI."""
#       return {"products": get_dropdown_options(), "durations": DURATION_OPTIONS}
#
#   @app.post("/compare/run")
#   async def compare(product_id: int, duration_months: int, city: str = "Delhi"):
#       """Trigger a full comparison scrape + AI analysis."""
#       if duration_months not in [3, 6, 9, 12]:
#           raise HTTPException(status_code=400, detail="duration_months must be 3, 6, 9, or 12")
#       result = await run_product_comparison(product_id, duration_months, city)
#       return asdict(result)


# ════════════════════════════════════════════════════════════
# SECTION 9 — CELERY TASK WRAPPER
#   For background execution (don't block the HTTP request)
# ════════════════════════════════════════════════════════════

# In your celery_tasks.py (NEW file, does not modify Phase 1):
#
#   from celery import Celery
#   from compare_product import run_product_comparison
#   import asyncio
#
#   celery_app = Celery("pricewatch", broker="redis://localhost:6379/0")
#
#   @celery_app.task(bind=True, max_retries=3, default_retry_delay=120)
#   def compare_product_task(self, product_id: int, duration_months: int, city: str = "Delhi"):
#       try:
#           result = asyncio.run(run_product_comparison(product_id, duration_months, city))
#           # Save result to DB here (pc_schema.sql tables)
#           return {"comparison_id": result.comparison_id, "status": "done"}
#       except Exception as exc:
#           raise self.retry(exc=exc)


# ════════════════════════════════════════════════════════════
# SECTION 10 — DB PERSISTENCE HELPER
#   Call after run_product_comparison() to save to PostgreSQL.
# ════════════════════════════════════════════════════════════

async def save_comparison_to_db(result: ComparisonResult, db_conn) -> str:
    """
    Persist a ComparisonResult to the pc_* tables.
    db_conn: asyncpg connection or SQLAlchemy async session.

    Returns the snapshot UUID.
    """
    snapshot_id = result.comparison_id

    # 1. Insert snapshot
    await db_conn.execute("""
        INSERT INTO pc_comparison_snapshots
            (id, product_id, duration_months, rentbasket_surface_price,
             rentbasket_monthly_total, ai_analysis_json, ai_immediate_action,
             ai_action_text, ai_recommendation, ai_winner, ai_rentbasket_rank)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
    """,
        snapshot_id,
        result.product_id,
        result.duration_months,
        result.rentbasket.monthly_price,
        result.rentbasket.monthly_price,
        json.dumps(result.ai_analysis),
        result.ai_analysis.get("immediate_action_needed", False) if result.ai_analysis else False,
        result.ai_analysis.get("action_summary") if result.ai_analysis else None,
        json.dumps(result.ai_analysis.get("rentbasket_recommendations", [])) if result.ai_analysis else None,
        result.ai_analysis.get("competitor_ranking", [{}])[0].get("slug") if result.ai_analysis else None,
        result.rentbasket_rank,
    )

    # 2. Insert price results
    for rec in result.competitors:
        result_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO pc_price_results (
                id, product_id, competitor_slug, duration_months,
                surface_price, surface_price_label,
                base_monthly_rent, gst_amount, gst_pct,
                insurance_fee, security_deposit, delivery_fee, other_fees_json,
                total_first_month, total_monthly_ongoing, total_contract_value,
                matched_product_name, match_confidence, is_exact_match, match_notes,
                source_url, checkout_url, is_checkout_verified,
                is_product_available, extraction_confidence, raw_extraction_json,
                scraped_at
            ) VALUES (
                $1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,
                $17,$18,$19,$20,$21,$22,$23,$24,$25,$26,$27
            )
        """,
            result_id,
            result.product_id, rec.competitor_slug, rec.duration_months,
            rec.surface_price, rec.surface_price_label,
            rec.base_monthly_rent, rec.gst_amount, rec.gst_pct,
            rec.insurance_fee, rec.security_deposit, rec.delivery_fee,
            json.dumps(rec.other_fees),
            rec.total_first_month, rec.total_monthly_ongoing, rec.total_contract_value,
            rec.matched_product_name, rec.match_confidence, rec.is_exact_match, rec.match_notes,
            rec.source_url, rec.checkout_url, rec.is_checkout_verified,
            rec.is_product_available, rec.extraction_confidence,
            json.dumps(rec.raw_json) if rec.raw_json else None,
            rec.scraped_at,
        )

        # 3. Link to snapshot
        await db_conn.execute("""
            INSERT INTO pc_snapshot_results (snapshot_id, result_id) VALUES ($1, $2)
        """, snapshot_id, result_id)

    # 4. Refresh materialised view
    await db_conn.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY pc_latest_prices")

    return snapshot_id
