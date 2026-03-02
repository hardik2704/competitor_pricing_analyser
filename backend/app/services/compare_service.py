"""
Compare Service — Product comparison orchestrator.
Adapted from feature new/compare_product.py into the existing service pattern.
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
from pathlib import Path

import httpx

# Load .env file BEFORE reading env vars
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parents[3] / ".env"  # backend/app/services -> root
    load_dotenv(_env_path)
except ImportError:
    pass

from app.data.products import id_to_name, id_to_price, calculate_rent, duration_dict
from app.data.competitor_synonyms import (
    COMPETITOR_SYNONYMS, COMPETITOR_BASES, DURATION_LABEL_MAP,
    get_competitor_config, is_product_trackable,
)

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
SCRAPER_LLM = os.environ.get("SCRAPER_LLM", "anthropic")

# ── Duration options for the dropdown ──
DURATION_OPTIONS = [
    {"value": 3, "label": "3 Months"},
    {"value": 6, "label": "6 Months"},
    {"value": 9, "label": "9 Months"},
    {"value": 12, "label": "12 Months"},
]

# Stealth headers
STEALTH_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
    "Accept": "text/html,application/xhtml+xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Sec-Ch-Ua-Mobile": "?1",
    "Sec-Ch-Ua-Platform": '"Android"',
}


# ═══════════════════════════════════════════════════════════
# DATA MODELS
# ═══════════════════════════════════════════════════════════

@dataclass
class CompetitorPriceRecord:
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
    other_fees: list[dict] = field(default_factory=list)
    total_first_month: Optional[float] = None
    total_monthly_ongoing: Optional[float] = None
    total_contract_value: Optional[float] = None
    matched_product_name: Optional[str] = None
    match_confidence: float = 0.0
    is_exact_match: bool = False
    match_notes: Optional[str] = None
    source_url: Optional[str] = None
    checkout_url: Optional[str] = None
    is_checkout_verified: bool = False
    is_product_available: bool = True
    extraction_confidence: float = 0.0
    raw_json: Optional[dict] = None
    scraped_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    error: Optional[str] = None


@dataclass
class RentBasketPrice:
    product_id: int
    product_name: str
    duration_months: int
    monthly_price: int
    estimated_total: int


@dataclass
class ComparisonResult:
    comparison_id: str
    product_id: int
    product_name: str
    duration_months: int
    rentbasket: RentBasketPrice
    competitors: list[CompetitorPriceRecord]
    ai_analysis: Optional[dict] = None
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def all_monthly_totals(self) -> dict[str, Optional[float]]:
        out = {"rentbasket": float(self.rentbasket.monthly_price)}
        for c in self.competitors:
            out[c.competitor_slug] = c.total_monthly_ongoing
        return out

    @property
    def cheapest_slug(self) -> str:
        totals = {k: v for k, v in self.all_monthly_totals.items() if v is not None}
        return min(totals, key=totals.get) if totals else "rentbasket"

    @property
    def rentbasket_rank(self) -> int:
        totals = sorted(
            [(k, v) for k, v in self.all_monthly_totals.items() if v is not None],
            key=lambda x: x[1],
        )
        for rank, (slug, _) in enumerate(totals, 1):
            if slug == "rentbasket":
                return rank
        return -1


# ═══════════════════════════════════════════════════════════
# DROPDOWN BUILDER
# ═══════════════════════════════════════════════════════════

def _infer_category(name: str) -> str:
    n = name.lower()
    if "sofa" in n or "puffy" in n:      return "Sofa"
    if "bed" in n:                        return "Bed"
    if "mattress" in n:                   return "Mattress"
    if "fridge" in n or "refrigerator" in n: return "Fridge"
    if "washing" in n:                    return "Washing Machine"
    if "ac" in n or "air conditioner" in n: return "AC"
    if "tv" in n or "led" in n:           return "TV"
    if "geyser" in n or "water heater" in n: return "Geyser"
    if "inverter" in n:                   return "Inverter"
    if "dining" in n:                     return "Dining Table"
    if "study table" in n or "desk" in n: return "Study Table"
    if "chair" in n:                      return "Chair"
    if "table" in n:                      return "Table"
    if "purifier" in n or " ro" in n:     return "Water Purifier"
    if "microwave" in n:                  return "Microwave"
    if "chimney" in n:                    return "Chimney"
    if "gas stove" in n or "burner" in n: return "Gas Stove"
    if "shelf" in n or "rack" in n:       return "Storage"
    if "dressing" in n:                   return "Dressing Table"
    return "Other"


def get_dropdown_options() -> list[dict]:
    """Returns sorted product list for the <select> dropdown."""
    options = []
    for pid, name in sorted(id_to_name.items(), key=lambda x: x[1]):
        prices = {dur: calculate_rent(pid, dur, "months") for dur in [3, 6, 9, 12]}
        options.append({
            "id": pid,
            "label": name,
            "category": _infer_category(name),
            "trackable": is_product_trackable(pid),
            "rentbasket_prices": prices,
        })
    return options


# ═══════════════════════════════════════════════════════════
# LLM CALLERS
# ═══════════════════════════════════════════════════════════

async def _call_llm_json(prompt: str, model: str = None) -> dict:
    if model is None:
        # Auto-detect: prefer whichever API key is actually set
        if ANTHROPIC_API_KEY and SCRAPER_LLM == "anthropic":
            model = "claude-sonnet-4-20250514"
        elif OPENAI_API_KEY:
            model = "gpt-4o-mini"  # fast + cheap
        elif ANTHROPIC_API_KEY:
            model = "claude-sonnet-4-20250514"
        else:
            logger.warning("No LLM API key set")
            return {}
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
                "model": model, "max_tokens": 2048,
                "messages": [{"role": "user", "content": prompt}],
                "system": "You are a precise JSON-returning agent. Return ONLY valid JSON.",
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
                    {"role": "system", "content": "Return ONLY valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.1,
            },
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"].strip()
        return _safe_parse_json(text)


def _safe_parse_json(text: str) -> dict:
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


# ═══════════════════════════════════════════════════════════
# SCRAPER (Playwright + LLM agent)
# ═══════════════════════════════════════════════════════════

async def scrape_competitor_product(
    product_id: int, competitor_slug: str,
    duration_months: int, browser,
) -> CompetitorPriceRecord:
    config = get_competitor_config(product_id, competitor_slug)
    comp_name = {
        "rentomojo": "RentoMojo", "furlenco": "Furlenco",
        "rentickle": "Rentickle", "cityfurnish": "CityFurnish",
    }.get(competitor_slug, competitor_slug)

    record = CompetitorPriceRecord(
        competitor_slug=competitor_slug,
        competitor_name=comp_name,
        duration_months=duration_months,
    )

    if not config:
        record.is_product_available = False
        record.error = "No competitor mapping defined for this product"
        return record

    base_url = COMPETITOR_BASES[competitor_slug]
    dur_label = DURATION_LABEL_MAP[competitor_slug].get(
        duration_months, str(duration_months)
    )
    search_q = config["search_query"]

    context = await browser.new_context(
        viewport={"width": 390, "height": 844},
        extra_http_headers=STEALTH_HEADERS,
        locale="en-IN", timezone_id="Asia/Kolkata",
    )
    page = await context.new_page()

    try:
        start_url = base_url
        if config.get("url_slug"):
            start_url = base_url + config["url_slug"]
        await page.goto(start_url, wait_until="domcontentloaded", timeout=30_000)
        await page.wait_for_timeout(1500)

        # Search
        page_text = await page.inner_text("body")
        search_action = await _llm_decide_search_action(page_text, competitor_slug, search_q)
        if search_action.get("use_search_box"):
            try:
                sel = search_action.get("selector", "[placeholder*='Search']")
                await page.click(sel, timeout=5000)
                await page.type(sel, search_q, delay=60)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(2000)
            except Exception:
                await page.goto(base_url + config.get("url_slug", ""), timeout=20_000)
                await page.wait_for_timeout(1500)

        # Find product
        page_text = await page.inner_text("body")
        record.source_url = page.url
        product_action = await _llm_find_product(
            page_text[:6000], id_to_name[product_id], search_q,
            competitor_slug, config.get("filters", {}),
        )

        if not product_action.get("found"):
            record.is_product_available = False
            record.error = product_action.get("reason", "Product not found")
            return record

        record.matched_product_name = product_action.get("product_title")
        record.match_confidence = product_action.get("confidence", 0.7)
        record.is_exact_match = product_action.get("is_exact_match", False)
        record.match_notes = product_action.get("match_notes")

        product_url = product_action.get("url")
        if product_url:
            await page.goto(product_url, wait_until="domcontentloaded", timeout=20_000)
            await page.wait_for_timeout(2000)
            record.source_url = product_url

        # Select duration
        dur_text = await page.inner_text("body")
        dur_action = await _llm_select_duration(
            dur_text[:4000], duration_months, dur_label, competitor_slug,
        )
        if dur_action.get("selector"):
            try:
                await page.click(dur_action["selector"], timeout=5000)
                await page.wait_for_timeout(1000)
            except Exception:
                logger.warning(f"[{competitor_slug}] Duration selector click failed")

        # Extract surface price
        after_text = await page.inner_text("body")
        surface = await _llm_extract_surface_price(after_text[:3000], competitor_slug)
        record.surface_price = surface.get("price")
        record.surface_price_label = surface.get("label")

        # Find checkout button
        checkout_action = await _llm_find_checkout_button(after_text[:3000], competitor_slug)
        if checkout_action.get("selector"):
            try:
                await page.click(checkout_action["selector"], timeout=5000)
                await page.wait_for_timeout(2500)
                record.checkout_url = page.url
            except Exception:
                logger.warning(f"[{competitor_slug}] Checkout button click failed")

        # Extract checkout prices
        checkout_text = await page.inner_text("body")
        checkout_data = await _llm_extract_checkout_prices(
            checkout_text[:5000], id_to_name[product_id],
            competitor_slug, duration_months,
        )

        record.base_monthly_rent = checkout_data.get("base_monthly_rent")
        record.gst_amount = checkout_data.get("gst_amount")
        record.gst_pct = checkout_data.get("gst_pct", 18.0)
        record.insurance_fee = checkout_data.get("insurance_fee", 0.0)
        record.security_deposit = checkout_data.get("security_deposit", 0.0)
        record.delivery_fee = checkout_data.get("delivery_fee", 0.0)
        record.other_fees = checkout_data.get("other_fees", [])
        record.total_first_month = checkout_data.get("total_first_month")
        record.total_monthly_ongoing = checkout_data.get("total_monthly_ongoing")
        record.total_contract_value = checkout_data.get("total_contract_value")
        record.extraction_confidence = checkout_data.get("confidence", 0.0)
        record.is_checkout_verified = checkout_data.get("checkout_reached", False)
        record.raw_json = checkout_data

        # Fallback: derive totals if checkout not reached
        if not record.total_monthly_ongoing and record.surface_price:
            gst = record.surface_price * 0.18
            record.total_monthly_ongoing = round(record.surface_price + gst, 2)
            record.gst_amount = round(gst, 2)
            record.is_checkout_verified = False

        if record.total_monthly_ongoing and not record.total_contract_value:
            record.total_contract_value = round(
                record.total_monthly_ongoing * duration_months
                + (record.security_deposit or 0), 2
            )

    except Exception as exc:
        logger.error(f"[{competitor_slug}] Scrape failed: {exc}", exc_info=True)
        record.error = str(exc)
        record.is_product_available = False
    finally:
        await context.close()

    return record


# ═══════════════════════════════════════════════════════════
# LLM AGENT PROMPTS
# ═══════════════════════════════════════════════════════════

async def _llm_decide_search_action(page_text, competitor, search_query):
    prompt = f"""You are a web navigation agent on {competitor}'s website.
Page content (first 2000 chars): {page_text[:2000]}
Task: Find the search box to search for: "{search_query}"
Return JSON only: {{"use_search_box": true/false, "selector": "CSS selector or null", "confidence": 0.0-1.0, "reasoning": "one sentence"}}"""
    return await _call_llm_json(prompt)


async def _llm_find_product(page_text, product_name, search_query, competitor, filters):
    filter_str = ", ".join(f"{k}={v}" for k, v in filters.items()) if filters else "none"
    prompt = f"""You are a product matching agent on {competitor}'s website.
RentBasket product: "{product_name}", Search query: "{search_query}", Filters: {filter_str}
Page content: {page_text}
Find the CLOSEST equivalent. Match on SIZE and TYPE exactly.
Return JSON only: {{"found": true/false, "product_title": "title", "url": "URL or null", "is_exact_match": true/false, "confidence": 0.0-1.0, "match_notes": "notes", "reason": "why"}}"""
    return await _call_llm_json(prompt)


async def _llm_select_duration(page_text, duration_months, duration_label, competitor):
    prompt = f"""You are a web agent on {competitor}'s product page.
Target duration: {duration_months} months ("{duration_label}")
Page content: {page_text}
Find the {duration_months}-month selector.
Return JSON only: {{"found": true/false, "selector": "CSS selector or null", "element_text": "text", "confidence": 0.0-1.0}}"""
    return await _call_llm_json(prompt)


async def _llm_extract_surface_price(page_text, competitor):
    prompt = f"""You are a price extraction agent on {competitor}'s product page.
Page content: {page_text}
Extract the LISTED monthly rent (before GST/fees).
Return JSON only: {{"price": 1299.00, "label": "₹1,299/month", "confidence": 0.0-1.0}}"""
    return await _call_llm_json(prompt)


async def _llm_find_checkout_button(page_text, competitor):
    prompt = f"""You are a web agent on {competitor}'s product page.
Page content: {page_text}
Find the button toward checkout (NOT Pay Now). Labels: "Rent Now", "Add to Cart", etc.
Return JSON only: {{"found": true/false, "selector": "CSS selector or null", "button_text": "text", "confidence": 0.0-1.0}}"""
    return await _call_llm_json(prompt)


async def _llm_extract_checkout_prices(page_text, product_name, competitor, duration_months):
    prompt = f"""You are a pricing specialist on {competitor}'s order summary.
Product: {product_name}, Duration: {duration_months} months
Page content: {page_text}
Extract every cost component.
Return JSON only: {{"checkout_reached": true/false, "base_monthly_rent": 0.0, "gst_amount": 0.0, "gst_pct": 18.0, "insurance_fee": 0.0, "security_deposit": 0.0, "delivery_fee": 0.0, "other_fees": [], "total_first_month": 0.0, "total_monthly_ongoing": 0.0, "total_contract_value": 0.0, "confidence": 0.0-1.0}}"""
    return await _call_llm_json(prompt)


# ═══════════════════════════════════════════════════════════
# DIRECT SCRAPERS (no LLM required)
# Fallback: uses real URL patterns + known CSS selectors
# ═══════════════════════════════════════════════════════════

import re

_COMP_DISPLAY = {
    "rentomojo": "RentoMojo", "furlenco": "Furlenco",
    "rentickle": "Rentickle", "cityfurnish": "CityFurnish",
}

# Blacklist words to skip bundles, combos, furniture
# NOTE: these are matched as WHOLE WORDS (word boundaries) to prevent
# "machine" from blocking "microwave"
_SKIP_WORDS = [
    "purifier", "combo", "recliner", "sofa", "stick",
    "bench", "stand", "with fire", "with amazon",
    "dining", "cooler",
]
# Build regex: \b(word1|word2|...)\b
_SKIP_RE = re.compile(r'\b(' + '|'.join(re.escape(w) for w in _SKIP_WORDS) + r')\b', re.IGNORECASE)


def _parse_inr(text: str) -> Optional[float]:
    """Extract first ₹ price from text like '₹851/mo'."""
    m = re.search(r'₹\s*([\d,]+)', text.replace(' ', ''))
    if m:
        try:
            return float(m.group(1).replace(',', ''))
        except ValueError:
            pass
    return None


# Regex to extract sizes: handles 43, 20L, 43", 190 Litre, 20Ltr, etc.
_SIZE_RE = re.compile(r'(\d{2,3})\s*(?:L\b|Ltr|litre|inch|"|\'\')?', re.IGNORECASE)


def _score_product_card(card_text: str, search_query: str) -> float:
    """Score how well a product card matches the search query (0-1).
    
    Enforces STRICT size matching: if query has a size (e.g. 43),
    only cards with that exact size score positively.
    Uses word-boundary skip words to prevent false rejections.
    """
    card_lower = card_text.lower()

    # Reject if contains blacklisted words (whole-word match)
    if _SKIP_RE.search(card_lower):
        return 0.0

    # Clean card text before extracting sizes:
    # Remove prices (₹454, ₹1,021/mo), percentages (-43%OFF, 40%),
    # and rating prefixes (4.2 2.5K x1)
    clean_card = re.sub(r'₹\s*[\d,]+', '', card_text)         # Remove ₹ prices
    clean_card = re.sub(r'-?\d+%\s*\w*', '', clean_card)       # Remove -43%OFF, 40%
    clean_card = re.sub(r'\d+\.\d+\s+[\d.]+K?', '', clean_card)  # Remove 4.2 2.5K ratings
    clean_card = re.sub(r'\bx\d+\b', '', clean_card)           # Remove x1, x4
    clean_card = re.sub(r'/mo\b', '', clean_card)              # Remove /mo

    # Extract sizes using flexible regex (handles 20L, 43", 190 Litre)
    query_sizes = set(_SIZE_RE.findall(search_query))
    card_sizes = set(_SIZE_RE.findall(clean_card))

    # STRICT SIZE MATCHING: if query specifies a size, the card MUST contain it
    if query_sizes:
        if not query_sizes.intersection(card_sizes):
            return 0.0  # Wrong size entirely — reject

    # Extract important tokens from search query
    query_tokens = search_query.lower().split()
    # Filter out pure-number tokens and unit words (already handled by size check)
    _UNIT_WORDS = {'litre', 'ltr', 'inch', 'inches', 'mm', 'cm', 'l'}
    word_tokens = [t for t in query_tokens if not t.isdigit() and t not in _UNIT_WORDS]
    matched = sum(1 for t in word_tokens if t in card_lower)
    score = matched / max(len(word_tokens), 1)

    # Bonus for exact size match
    if query_sizes and query_sizes.intersection(card_sizes):
        score += 0.3

    # Penalize furniture-like items
    if any(w in card_lower for w in ['unit', 'table', 'rack']):
        score -= 0.5

    return min(max(score, 0.0), 1.0)


def _extract_best_from_cards(
    card_texts: list[str], search_query: str,
) -> tuple[Optional[str], Optional[float], float]:
    """From a list of card texts, find the best matching product and its price.
    Returns (product_name, price, confidence)."""
    best_name = None
    best_price = None
    best_score = 0.0

    for card_text in card_texts:
        score = _score_product_card(card_text, search_query)
        if score < 0.3:
            continue  # Too low a match

        price = _parse_inr(card_text)
        if not price or price < 100 or price > 20000:
            continue

        # Among matches pick highest score; tie-break on cheapest price
        if score > best_score or (score == best_score and best_price and price < best_price):
            # Extract product name (first line of card text, before "Monthly rent")
            name_part = card_text.split("Monthly rent")[0].split("₹")[0].strip()
            if not name_part:
                lines = card_text.strip().split('\n')
                name_part = lines[0].strip()
            best_name = name_part[:120]
            best_price = price
            best_score = score

    return best_name, best_price, best_score


def _fill_price_record(record: CompetitorPriceRecord, price: float, name: str,
                        confidence: float, duration_months: int):
    """Populate a CompetitorPriceRecord from a scraped surface price."""
    record.surface_price = price
    record.matched_product_name = name
    record.match_confidence = confidence
    gst = round(price * 0.18, 2)
    record.base_monthly_rent = price
    record.gst_amount = gst
    record.gst_pct = 18.0
    record.total_monthly_ongoing = round(price + gst, 2)
    record.total_contract_value = round((price + gst) * duration_months, 2)


async def _dismiss_overlays(page):
    """Try to close common popups/overlays."""
    for sel in [
        ".rm-overlay button", "button.close", "[aria-label='Close']",
        ".modal-close", ".popup-close", "[class*='close-btn']",
        "[class*='dismiss']", ".rm-btn__close",
    ]:
        try:
            btns = await page.query_selector_all(sel)
            for btn in btns:
                if await btn.is_visible():
                    await btn.click(timeout=1000, force=True)
                    await page.wait_for_timeout(300)
        except Exception:
            pass


async def _get_card_texts(page, selectors: list[str]) -> list[str]:
    """Try multiple CSS selectors and return inner text of matched elements."""
    for sel in selectors:
        cards = await page.query_selector_all(sel)
        if cards and len(cards) > 1:
            texts = []
            for card in cards[:30]:
                text = await card.inner_text()
                text = ' '.join(text.split())  # Normalize whitespace
                if len(text) > 10:
                    texts.append(text)
            if texts:
                return texts
    return []


async def _direct_scrape_rentomojo(
    page, search_query: str, duration_months: int, city: str,
    config: Optional[dict] = None,
) -> CompetitorPriceRecord:
    """RentoMojo direct scraper — handles city picker then uses search URL."""
    record = CompetitorPriceRecord(
        competitor_slug="rentomojo",
        competitor_name="RentoMojo",
        duration_months=duration_months,
    )
    city_slug = city.lower().replace(" ", "-").replace("ncr", "").strip("-") or "delhi"

    try:
        # Step 1: Visit homepage to trigger city picker
        await page.goto("https://www.rentomojo.com", wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(2000)

        # Step 2: Handle city picker
        try:
            city_input = await page.query_selector(".place-autocomplete-input")
            if city_input:
                await city_input.click()
                await city_input.fill(city)
                await page.wait_for_timeout(1500)
                # Click first autocomplete suggestion
                suggestion = await page.query_selector(".pac-item")
                if suggestion:
                    await suggestion.click()
                    await page.wait_for_timeout(500)
                # Click Proceed button
                proceed = await page.query_selector(".rm-btn__red, button[class*='proceed']")
                if proceed:
                    await proceed.click(force=True)
                    await page.wait_for_timeout(2000)
        except Exception:
            # Fallback: try setting city via localStorage
            await page.evaluate("""
                localStorage.setItem('selected_city',
                    JSON.stringify({city: 'delhi', city_name: 'Delhi, India'}));
            """)
            await page.wait_for_timeout(500)

        # Step 3: Navigate to search
        search_url = f"https://www.rentomojo.com/{city_slug}/search?search={search_query.replace(' ', '+')}"
        await page.goto(search_url, wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(5000)  # SPA needs extra time

        # Step 4: Remove any remaining overlays via JS
        await page.evaluate("document.querySelectorAll('.rm-overlay').forEach(e => e.remove())")
        await page.wait_for_timeout(500)

        record.source_url = page.url

        # Step 5: Parse product cards
        card_texts = await _get_card_texts(page, [
            "[class*='product-card']",
            "[class*='search-product']",
            "[class*='ProductCard']",
        ])

        if card_texts:
            name, price, score = _extract_best_from_cards(card_texts, search_query)
            if name and price:
                _fill_price_record(record, price, name, min(score, 0.95), duration_months)
            else:
                record.is_product_available = False
                record.error = f"No matching product in {len(card_texts)} cards"
        else:
            record.is_product_available = False
            record.error = "No product cards found on search page"

    except Exception as e:
        record.error = str(e)
        record.is_product_available = False
        logger.error(f"[rentomojo] Direct scrape failed: {e}")

    return record


async def _direct_scrape_furlenco(
    page, search_query: str, duration_months: int, city: str,
    config: Optional[dict] = None,
) -> CompetitorPriceRecord:
    """Furlenco direct scraper — extracts __NEXT_DATA__ from SSR HTML.
    
    Furlenco is a Next.js app. Instead of trying to render the SPA
    (which fails in headless), we extract product data from the 
    __NEXT_DATA__ JSON that's embedded in the server-rendered HTML.
    Uses category URLs like /delhi/microwave-on-rent for reliable navigation.
    """
    record = CompetitorPriceRecord(
        competitor_slug="furlenco",
        competitor_name="Furlenco",
        duration_months=duration_months,
    )

    # Furlenco category URL mapping (city-specific)
    _FURLENCO_CATEGORIES = {
        "microwave": "microwave-on-rent",
        "tv": "tv-on-rent",
        "washing": "washing-machine-on-rent",
        "fridge": "fridge-on-rent",
        "refrigerator": "fridge-on-rent",
        "ac": "ac-on-rent",
        "air conditioner": "ac-on-rent",
        "bed": "bed-on-rent",
        "sofa": "sofa-on-rent",
        "table": "study-table-on-rent",
        "chair": "chair-on-rent",
        "water purifier": "water-purifier-on-rent",
        "mattress": "mattress-on-rent",
        "wardrobe": "wardrobe-on-rent",
    }

    try:
        city_slug = city.lower().replace(' ', '-')
        
        # Step 1: Determine the best URL to try
        # Try category URL first (more reliable), then search
        category_slug = None
        query_lower = search_query.lower()
        for keyword, slug in _FURLENCO_CATEGORIES.items():
            if keyword in query_lower:
                category_slug = slug
                break
        
        if category_slug:
            target_url = f"https://www.furlenco.com/{city_slug}/{category_slug}"
        else:
            target_url = f"https://www.furlenco.com/search/results?q={search_query.replace(' ', '+')}"
        
        # Step 2: Navigate and extract __NEXT_DATA__
        await page.goto(target_url, wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(3000)
        record.source_url = page.url

        # Step 3: Extract __NEXT_DATA__ JSON from the page
        next_data = None
        try:
            next_data_text = await page.evaluate("""
                () => {
                    const el = document.getElementById('__NEXT_DATA__');
                    return el ? el.textContent : null;
                }
            """)
            if next_data_text:
                next_data = json.loads(next_data_text)
                logger.info(f"[furlenco] Extracted __NEXT_DATA__ ({len(next_data_text)} chars)")
        except Exception as e:
            logger.warning(f"[furlenco] __NEXT_DATA__ extraction failed: {e}")

        # Step 4: Parse products from __NEXT_DATA__
        found = False
        if next_data:
            try:
                page_props = next_data.get("props", {}).get("pageProps", {})
                
                # Look for products in various possible locations
                products = None
                for key in ["products", "productList", "data", "items", "results",
                            "categoryProducts", "searchResults"]:
                    if key in page_props:
                        products = page_props[key]
                        break
                
                # Deep search: traverse nested dicts to find product arrays
                if not products:
                    def _find_products(obj, depth=0):
                        if depth > 4:
                            return None
                        if isinstance(obj, list) and len(obj) > 0:
                            if isinstance(obj[0], dict) and any(
                                k in obj[0] for k in ['name', 'title', 'productName', 'rent', 'price']
                            ):
                                return obj
                        if isinstance(obj, dict):
                            for v in obj.values():
                                result = _find_products(v, depth + 1)
                                if result:
                                    return result
                        return None
                    products = _find_products(page_props)

                if products and isinstance(products, list):
                    logger.info(f"[furlenco] Found {len(products)} products in __NEXT_DATA__")
                    best_score = 0.0
                    best_product = None
                    
                    for prod in products:
                        if not isinstance(prod, dict):
                            continue
                        name = (prod.get("name") or prod.get("title") or
                                prod.get("productName") or prod.get("product_name") or "")
                        
                        # Try various price fields
                        price_val = 0
                        for pkey in ["rent", "price", "monthlyRent", "monthly_rent",
                                     "rentPrice", "displayPrice", "rentAmount"]:
                            v = prod.get(pkey)
                            if v:
                                if isinstance(v, (int, float)):
                                    price_val = float(v)
                                elif isinstance(v, str):
                                    price_val = _parse_inr(v) or 0
                                if price_val > 50:
                                    break
                        
                        if not name or price_val < 50:
                            continue
                        
                        score = _score_product_card(name, search_query)
                        if score > best_score:
                            best_score = score
                            best_product = (name, price_val)
                    
                    if best_product and best_score > 0.3:
                        _fill_price_record(record, best_product[1], best_product[0][:120],
                                          min(best_score, 0.95), duration_months)
                        found = True
                        
            except Exception as e:
                logger.warning(f"[furlenco] __NEXT_DATA__ parsing error: {e}")

        # Step 5: Fallback — DOM-based card parsing
        if not found:
            card_texts = await _get_card_texts(page, [
                "a[href*='/rent/products/']",
                "[class*='product']",
                "[class*='ProductCard']",
                "[class*='card']",
            ])

            if card_texts:
                name, price, score = _extract_best_from_cards(card_texts, search_query)
                if name and price:
                    _fill_price_record(record, price, name, min(score, 0.90), duration_months)
                    found = True

        # Step 6: Final fallback — body text parsing
        if not found:
            body = await page.inner_text("body")
            if len(body) > 200:
                pseudo_cards = []
                buf = []
                for line in body.split('\n'):
                    line = line.strip()
                    if not line:
                        if buf:
                            pseudo_cards.append(' '.join(buf))
                            buf = []
                        continue
                    buf.append(line)
                if buf:
                    pseudo_cards.append(' '.join(buf))
                
                name, price, score = _extract_best_from_cards(pseudo_cards, search_query)
                if name and price:
                    _fill_price_record(record, price, name, min(score, 0.70), duration_months)
                else:
                    record.is_product_available = False
                    record.error = "No matching product on Furlenco"
            else:
                record.is_product_available = False
                record.error = "Furlenco page empty (headless)"

    except Exception as e:
        record.error = str(e)
        record.is_product_available = False
        logger.error(f"[furlenco] Direct scrape failed: {e}")

    return record


async def _direct_scrape_rentickle(
    page, search_query: str, duration_months: int, city: str,
    config: Optional[dict] = None,
) -> CompetitorPriceRecord:
    """Rentickle direct scraper — Magento-style catalogsearch, city picker.
    
    Rentickle's search only works with short queries (e.g. 'tv' not '43 inch smart tv').
    We extract the core product keyword and rely on _score_product_card for size filtering.
    """
    record = CompetitorPriceRecord(
        competitor_slug="rentickle",
        competitor_name="Rentickle",
        duration_months=duration_months,
    )

    # Extract simple keyword for Rentickle search (e.g., 'tv' from '43 inch smart tv')
    _CATEGORY_KEYWORDS = {
        'tv', 'led', 'fridge', 'refrigerator', 'washing', 'ac', 'geyser',
        'microwave', 'sofa', 'bed', 'table', 'chair', 'desk', 'wardrobe',
        'mattress', 'cooler', 'purifier',
    }
    simple_keyword = None
    for token in search_query.lower().split():
        if token in _CATEGORY_KEYWORDS:
            simple_keyword = token
            break
    if not simple_keyword:
        simple_keyword = search_query.split()[0] if search_query else "tv"

    try:
        city_slug = city.lower().replace(" ", "-") or "delhi"

        # Step 1: Visit homepage to handle city picker
        await page.goto("https://www.rentickle.com", wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(2000)

        # Step 2: Handle city picker
        try:
            delhi_btn = await page.query_selector("text=Delhi")
            if not delhi_btn:
                delhi_btn = await page.query_selector("[data-city='delhi']")
            if delhi_btn and await delhi_btn.is_visible():
                await delhi_btn.click(force=True)
                await page.wait_for_timeout(2000)
        except Exception:
            pass

        # Step 3: Search with simple keyword
        search_url = f"https://www.rentickle.com/{city_slug}/catalogsearch/result?q={simple_keyword}"
        await page.goto(search_url, wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(4000)
        record.source_url = page.url

        card_texts = await _get_card_texts(page, [
            "a[class*='cursor-pointer']",
            "[class*='product']",
            "[class*='card']",
        ])

        if not card_texts:
            # Fallback: try category URL from config
            url_slug = config.get("url_slug", "") if config else ""
            if url_slug:
                category_url = f"https://www.rentickle.com/{city_slug}{url_slug}"
                await page.goto(category_url, wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(4000)
                record.source_url = page.url
                card_texts = await _get_card_texts(page, [
                    "a[class*='cursor-pointer']",
                    "[class*='product']",
                    "[class*='card']",
                ])

        if card_texts:
            # Use the ORIGINAL full search_query for scoring (strict size matching)
            name, price, score = _extract_best_from_cards(card_texts, search_query)
            if name and price:
                # Rentickle adds 10% protection fee + 18% GST
                protection_fee = round(price * 0.10, 2)
                base_plus_protection = price + protection_fee
                gst = round(base_plus_protection * 0.18, 2)
                record.surface_price = price
                record.matched_product_name = name
                record.match_confidence = min(score, 0.85)
                record.base_monthly_rent = price
                record.insurance_fee = protection_fee
                record.gst_amount = gst
                record.gst_pct = 18.0
                record.total_monthly_ongoing = round(base_plus_protection + gst, 2)
                record.total_contract_value = round(
                    (base_plus_protection + gst) * duration_months, 2
                )
            else:
                record.is_product_available = False
                record.error = f"No matching product in {len(card_texts)} cards (searched: '{simple_keyword}')"
        else:
            record.is_product_available = False
            record.error = "Product not found on Rentickle"

    except Exception as e:
        record.error = str(e)
        record.is_product_available = False
        logger.error(f"[rentickle] Direct scrape failed: {e}")

    return record


# CityFurnish category slug mapping
_CF_CATEGORY_MAP = {
    "/tv": "tv-rentals",
    "/refrigerator": "refrigerator-on-rent",
    "/washing-machine": "washing-machine-on-rent",
    "/ac": "ac-on-rent",
    "/geyser": "geyser-on-rent",
    "/microwave": "microwave-on-rent",
    "/bed": "bed-on-rent",
    "/sofa": "sofa-on-rent",
    "/mattress": "mattress-on-rent",
}


async def _direct_scrape_cityfurnish(
    page, search_query: str, duration_months: int, city: str,
    config: Optional[dict] = None,
) -> CompetitorPriceRecord:
    """CityFurnish direct scraper — uses category URL, city picker."""
    record = CompetitorPriceRecord(
        competitor_slug="cityfurnish",
        competitor_name="CityFurnish",
        duration_months=duration_months,
    )

    try:
        city_slug = city.lower().replace(" ", "-") or "delhi"

        # Step 1: Visit homepage to handle city picker
        await page.goto("https://cityfurnish.com", wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(2000)

        # Step 2: Handle city picker
        try:
            delhi_btn = await page.query_selector("text=Delhi")
            if not delhi_btn:
                delhi_btn = await page.query_selector("text=Delhi NCR")
            if delhi_btn and await delhi_btn.is_visible():
                await delhi_btn.click(force=True)
                await page.wait_for_timeout(2000)
        except Exception:
            pass

        # Step 3: Navigate to category URL (more reliable than search)
        url_slug = config.get("url_slug", "") if config else ""
        category_key = _CF_CATEGORY_MAP.get(url_slug)
        
        if category_key:
            category_url = f"https://cityfurnish.com/{city_slug}/{category_key}"
        else:
            # Fallback: use search
            category_url = f"https://cityfurnish.com/search/{search_query.replace(' ', '+')}"

        await page.goto(category_url, wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(4000)
        record.source_url = page.url

        # Step 4: Parse product cards
        card_texts = await _get_card_texts(page, [
            "[class*='product_card']",
            "[class*='product']",
            "[class*='card']",
        ])

        if not card_texts:
            # Fallback: try search URL
            search_url = f"https://cityfurnish.com/search/{search_query.replace(' ', '+')}"
            await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(4000)
            record.source_url = page.url
            card_texts = await _get_card_texts(page, [
                "[class*='product']",
                "[class*='card']",
            ])

        if card_texts:
            name, price, score = _extract_best_from_cards(card_texts, search_query)
            if name and price:
                _fill_price_record(record, price, name, min(score, 0.85), duration_months)
            else:
                record.is_product_available = False
                record.error = f"No matching product in {len(card_texts)} cards"
        else:
            # Final fallback: body text parsing
            body = await page.inner_text("body")
            pseudo_cards = [' '.join(chunk.split()) for chunk in body.split('\n\n') if chunk.strip()]
            name, price, score = _extract_best_from_cards(pseudo_cards, search_query)
            if name and price:
                _fill_price_record(record, price, name, min(score, 0.65), duration_months)
            else:
                record.is_product_available = False
                record.error = "Product not found on CityFurnish"

    except Exception as e:
        record.error = str(e)
        record.is_product_available = False
        logger.error(f"[cityfurnish] Direct scrape failed: {e}")

    return record


_DIRECT_SCRAPERS = {
    "rentomojo": _direct_scrape_rentomojo,
    "furlenco": _direct_scrape_furlenco,
    "rentickle": _direct_scrape_rentickle,
    "cityfurnish": _direct_scrape_cityfurnish,
}


async def _scrape_direct(
    product_id: int, duration_months: int, city: str, browser,
) -> list[CompetitorPriceRecord]:
    """Run all 4 direct scrapers sequentially (to avoid rate-limits)."""
    records = []
    for slug, scraper_fn in _DIRECT_SCRAPERS.items():
        config = get_competitor_config(product_id, slug)
        if not config:
            records.append(CompetitorPriceRecord(
                competitor_slug=slug,
                competitor_name=_COMP_DISPLAY.get(slug, slug),
                duration_months=duration_months,
                is_product_available=False,
                error="No mapping",
            ))
            continue

        ctx = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            locale="en-IN", timezone_id="Asia/Kolkata",
            extra_http_headers=STEALTH_HEADERS,
        )
        page = await ctx.new_page()
        try:
            rec = await scraper_fn(page, config["search_query"], duration_months, city, config=config)
            records.append(rec)
        except Exception as e:
            records.append(CompetitorPriceRecord(
                competitor_slug=slug,
                competitor_name=_COMP_DISPLAY.get(slug, slug),
                duration_months=duration_months,
                is_product_available=False,
                error=str(e),
            ))
        finally:
            await ctx.close()

    return records


# ═══════════════════════════════════════════════════════════
# GPT-4 ANALYSIS
# ═══════════════════════════════════════════════════════════

async def _run_gpt4_comparison_analysis(
    product_name: str, duration_months: int,
    rb_monthly: float, records: list[CompetitorPriceRecord],
) -> Optional[str]:
    """Generate a GPT-4 competitive pricing analysis."""
    competitor_lines = []
    for r in records:
        if r.surface_price:
            competitor_lines.append(
                f"- {r.competitor_name}: ₹{r.surface_price}/mo surface, "
                f"₹{r.total_monthly_ongoing}/mo total (GST+fees), "
                f"matched '{r.matched_product_name}' ({r.match_confidence:.0%} confidence)"
            )
        else:
            competitor_lines.append(f"- {r.competitor_name}: Not available ({r.error})")

    comp_text = "\n".join(competitor_lines) if competitor_lines else "No competitor data."

    prompt = f"""Analyze this competitive pricing data for rental furniture/appliances:

Product: {product_name}
Duration: {duration_months} months
RentBasket price: ₹{rb_monthly}/mo

Competitors:
{comp_text}

Provide a concise 3-4 sentence analysis covering:
1. How RentBasket compares on price
2. Key competitive advantages/disadvantages
3. One actionable recommendation

Keep it under 100 words. Be direct and data-driven."""

    result = await _call_llm_json(
        f"{prompt}\n\nReturn JSON: {{\"analysis\": \"your analysis text\"}}",
        model="gpt-4o-mini",
    )
    return result.get("analysis")


# ═══════════════════════════════════════════════════════════
# ORCHESTRATOR
# ═══════════════════════════════════════════════════════════

async def run_product_comparison(
    product_id: int, duration_months: int, city: str = "Delhi",
) -> ComparisonResult:
    if product_id not in id_to_name:
        raise ValueError(f"Unknown product_id: {product_id}")
    if duration_months not in [3, 6, 9, 12]:
        raise ValueError(f"duration_months must be 3, 6, 9, or 12")

    product_name = id_to_name[product_id]
    rb_monthly = calculate_rent(product_id, duration_months, "months")
    comparison_id = str(uuid.uuid4())

    # ALWAYS use direct scrapers for real pricing data.
    # The LLM agent hallucinated identical prices — direct scrapers
    # navigate to real pages and extract actual ₹ prices from the DOM.
    logger.info(f"[{comparison_id}] Starting: {product_name} | {duration_months}mo | mode=direct")

    competitors = ["rentomojo", "furlenco", "rentickle", "cityfurnish"]

    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox", "--disable-setuid-sandbox",
                    "--disable-blink-features=AutomationControlled",
                ],
            )

            records = await _scrape_direct(product_id, duration_months, city, browser)

            await browser.close()
    except ImportError:
        logger.warning("Playwright not installed — using empty competitor data")
        records = [
            CompetitorPriceRecord(
                competitor_slug=slug,
                competitor_name=_COMP_DISPLAY.get(slug, slug),
                duration_months=duration_months,
                is_product_available=False,
                error="Playwright not installed",
            )
            for slug in competitors
        ]

    # GPT-4 Analysis (skip if no OpenAI key)
    ai_analysis = None
    if OPENAI_API_KEY:
        try:
            ai_analysis = await _run_gpt4_comparison_analysis(
                product_name, duration_months, rb_monthly, records,
            )
        except Exception as e:
            logger.warning(f"GPT-4 analysis failed: {e}")
            ai_analysis = None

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

    logger.info(f"[{comparison_id}] Complete. Rank: {result.rentbasket_rank}")
    return result


# ═══════════════════════════════════════════════════════════
# DB PERSISTENCE (SQLAlchemy)
# ═══════════════════════════════════════════════════════════

async def save_comparison_to_db(result: ComparisonResult, db) -> int:
    """Persist a ComparisonResult to the pc_* tables via SQLAlchemy."""
    from app.models.pc_comparison import (
        PCPriceResult, PCComparisonSnapshot, PCSnapshotResult,
    )

    snapshot = PCComparisonSnapshot(
        comparison_uuid=result.comparison_id,
        product_id=result.product_id,
        duration_months=result.duration_months,
        rentbasket_surface_price=result.rentbasket.monthly_price,
        rentbasket_monthly_total=result.rentbasket.monthly_price,
        ai_analysis_json=result.ai_analysis,
        ai_immediate_action=(
            result.ai_analysis.get("immediate_action_needed", False)
            if result.ai_analysis else False
        ),
        ai_action_text=(
            result.ai_analysis.get("action_summary")
            if result.ai_analysis else None
        ),
        ai_winner=result.cheapest_slug,
        ai_rentbasket_rank=result.rentbasket_rank,
    )
    db.add(snapshot)
    await db.flush()

    for rec in result.competitors:
        price_result = PCPriceResult(
            product_id=result.product_id,
            competitor_slug=rec.competitor_slug,
            duration_months=rec.duration_months,
            surface_price=rec.surface_price,
            surface_price_label=rec.surface_price_label,
            base_monthly_rent=rec.base_monthly_rent,
            gst_amount=rec.gst_amount,
            gst_pct=rec.gst_pct,
            insurance_fee=rec.insurance_fee,
            security_deposit=rec.security_deposit,
            delivery_fee=rec.delivery_fee,
            other_fees_json=rec.other_fees,
            total_first_month=rec.total_first_month,
            total_monthly_ongoing=rec.total_monthly_ongoing,
            total_contract_value=rec.total_contract_value,
            matched_product_name=rec.matched_product_name,
            match_confidence=rec.match_confidence,
            is_exact_match=rec.is_exact_match,
            match_notes=rec.match_notes,
            source_url=rec.source_url,
            checkout_url=rec.checkout_url,
            is_checkout_verified=rec.is_checkout_verified,
            is_product_available=rec.is_product_available,
            extraction_confidence=rec.extraction_confidence,
            raw_extraction_json=rec.raw_json,
        )
        db.add(price_result)
        await db.flush()

        link = PCSnapshotResult(
            snapshot_id=snapshot.id, result_id=price_result.id,
        )
        db.add(link)

    await db.commit()
    return snapshot.id
