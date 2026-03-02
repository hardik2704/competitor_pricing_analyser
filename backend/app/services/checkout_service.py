"""
Checkout-Verified Pricing Service
==================================
Automates the full checkout flow on competitor websites:
1. Login with stored credentials
2. Find and navigate to the product page
3. Select duration, add to cart
4. Navigate to checkout/billing
5. Extract FULL billing breakdown (base rent, GST, insurance, deposit, delivery, total)
6. Remove item from cart (cleanup)

Anti-detection: rotating user agents, random delays, Hostinger VPS proxy support.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════

# Competitor credentials from .env
CREDENTIALS = {
    "rentomojo": {
        "email": os.environ.get("RENTOMOJO_EMAIL", ""),
        "password": os.environ.get("RENTOMOJO_PASS", ""),
    },
    "furlenco": {
        "email": os.environ.get("FURLENCO_EMAIL", ""),
        "password": os.environ.get("FURLENCO_PASS", ""),
    },
    "rentickle": {
        "email": os.environ.get("RENTICKLE_EMAIL", ""),
        "password": os.environ.get("RENTICKLE_PASS", ""),
    },
    "cityfurnish": {
        "email": os.environ.get("CITYFURNISH_EMAIL", ""),
        "password": os.environ.get("CITYFURNISH_PASS", ""),
    },
}

PROXY_URL = os.environ.get("PROXY_URL", "")

# ═══════════════════════════════════════════════════════════
# ANTI-DETECTION UTILITIES
# ═══════════════════════════════════════════════════════════

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.3; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0",
]


def _random_ua() -> str:
    return random.choice(_USER_AGENTS)


async def _random_delay(min_s: float = 0.5, max_s: float = 2.0):
    """Human-like random delay to avoid bot detection."""
    await asyncio.sleep(random.uniform(min_s, max_s))


async def _human_type(page, selector: str, text: str):
    """Type text with human-like delays between keystrokes."""
    el = await page.query_selector(selector)
    if el:
        await el.click()
        for char in text:
            await page.keyboard.type(char, delay=random.randint(30, 120))
        await _random_delay(0.3, 0.8)


# ═══════════════════════════════════════════════════════════
# BILLING BREAKDOWN DATA MODEL
# ═══════════════════════════════════════════════════════════

@dataclass
class BillingBreakdown:
    """Full billing breakdown extracted from the checkout page."""
    competitor_slug: str
    competitor_name: str
    product_name: str
    matched_product_name: Optional[str] = None
    duration_months: int = 12

    # Price breakdown
    base_monthly_rent: Optional[float] = None
    gst_pct: float = 18.0
    gst_amount: Optional[float] = None
    insurance_fee: Optional[float] = None
    security_deposit: Optional[float] = None
    refundable_deposit: Optional[float] = None
    delivery_fee: Optional[float] = None
    installation_fee: Optional[float] = None
    platform_fee: Optional[float] = None
    other_fees: list[dict] = field(default_factory=list)

    # Totals
    first_month_total: Optional[float] = None
    monthly_ongoing: Optional[float] = None
    total_contract_value: Optional[float] = None

    # Meta
    source_url: Optional[str] = None
    checkout_url: Optional[str] = None
    is_checkout_verified: bool = False
    cart_cleared: bool = False
    match_confidence: float = 0.0
    error: Optional[str] = None
    scraped_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CartComparisonResult:
    """Result of comparing a multi-product cart across competitors."""
    comparison_id: str
    items: list[dict]  # [{product_id, product_name, duration_months}]
    rentbasket_total: float
    competitor_carts: dict[str, list[BillingBreakdown]]  # slug → breakdowns
    competitor_totals: dict[str, float]  # slug → total monthly
    cheapest_competitor: Optional[str] = None
    rentbasket_rank: int = 1
    ai_analysis: Optional[str] = None
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


# ═══════════════════════════════════════════════════════════
# BROWSER CONTEXT FACTORY
# ═══════════════════════════════════════════════════════════

async def _create_stealth_context(browser, proxy_url: str = ""):
    """Create a Playwright browser context with anti-detection features."""
    context_opts = {
        "viewport": {"width": 1366, "height": 768},
        "user_agent": _random_ua(),
        "locale": "en-IN",
        "timezone_id": "Asia/Kolkata",
        "extra_http_headers": {
            "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
        },
    }

    if proxy_url:
        context_opts["proxy"] = {"server": proxy_url}

    ctx = await browser.new_context(**context_opts)

    # Inject stealth scripts to evade bot detection
    await ctx.add_init_script("""
        // Override navigator.webdriver
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        
        // Override chrome detection
        window.chrome = { runtime: {} };
        
        // Override permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
        
        // Override plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5],
        });
        
        // Override languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-IN', 'en-US', 'en'],
        });
    """)

    return ctx


# ═══════════════════════════════════════════════════════════
# PRICE EXTRACTION HELPERS
# ═══════════════════════════════════════════════════════════

def _parse_inr(text: str) -> Optional[float]:
    """Extract ₹ price from text like '₹851/mo' or '₹ 1,234'."""
    m = re.search(r'₹\s*([\d,]+(?:\.\d{1,2})?)', text.replace(' ', ''))
    if m:
        try:
            return float(m.group(1).replace(',', ''))
        except ValueError:
            pass
    return None


def _extract_all_prices(text: str) -> list[float]:
    """Extract all ₹ prices from text."""
    matches = re.findall(r'₹\s*([\d,]+(?:\.\d{1,2})?)', text.replace(' ', ''))
    prices = []
    for m in matches:
        try:
            prices.append(float(m.replace(',', '')))
        except ValueError:
            pass
    return prices


def _parse_billing_from_text(text: str) -> dict:
    """Parse billing line items from checkout page text.
    
    Looks for patterns like:
      Monthly Rent     ₹529
      GST (18%)        ₹95.22
      Security Deposit ₹2,000
      Delivery         ₹499
      Insurance        ₹99
    """
    result = {}
    text_lower = text.lower()
    lines = text.split('\n')

    for line in lines:
        line_lower = line.lower().strip()
        price = _parse_inr(line)
        if not price:
            continue

        if any(k in line_lower for k in ['monthly rent', 'base rent', 'rent/month', 'rental']):
            if 'total' not in line_lower and 'grand' not in line_lower:
                result['base_monthly_rent'] = price
        elif 'gst' in line_lower or 'tax' in line_lower:
            result['gst_amount'] = price
            pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%', line)
            if pct_match:
                result['gst_pct'] = float(pct_match.group(1))
        elif any(k in line_lower for k in ['security deposit', 'refundable deposit']):
            result['security_deposit'] = price
            if 'refundable' in line_lower:
                result['refundable_deposit'] = price
        elif any(k in line_lower for k in ['delivery', 'shipping']):
            result['delivery_fee'] = price
        elif 'insurance' in line_lower or 'damage' in line_lower:
            result['insurance_fee'] = price
        elif any(k in line_lower for k in ['installation', 'setup']):
            result['installation_fee'] = price
        elif any(k in line_lower for k in ['platform', 'service fee', 'convenience']):
            result['platform_fee'] = price
        elif any(k in line_lower for k in ['total', 'grand total', 'amount due', 'payable']):
            if 'first' in line_lower or 'month 1' in line_lower:
                result['first_month_total'] = price
            elif 'monthly' in line_lower or 'ongoing' in line_lower or 'recurring' in line_lower:
                result['monthly_ongoing'] = price
            else:
                result['first_month_total'] = price  # default to first month

    return result


# ═══════════════════════════════════════════════════════════
# INDIVIDUAL COMPETITOR CHECKOUT SCRAPERS
# ═══════════════════════════════════════════════════════════


async def _checkout_scrape_rentomojo(
    browser, product_name: str, search_query: str,
    duration_months: int, city: str, config: dict,
) -> BillingBreakdown:
    """RentoMojo checkout flow:
    1. Login with email/password
    2. Search → find product → click into detail page
    3. Select duration → click 'Rent Now' / 'Add to Cart'
    4. Go to cart → extract billing breakdown
    5. Remove item from cart → cleanup
    """
    breakdown = BillingBreakdown(
        competitor_slug="rentomojo",
        competitor_name="RentoMojo",
        product_name=product_name,
        duration_months=duration_months,
    )

    creds = CREDENTIALS["rentomojo"]
    if not creds["email"] or not creds["password"]:
        breakdown.error = "No RentoMojo credentials configured (set RENTOMOJO_EMAIL/PASS in .env)"
        return breakdown

    ctx = await _create_stealth_context(browser, PROXY_URL)
    page = await ctx.new_page()

    try:
        # Step 1: Login
        logger.info("[rentomojo-checkout] Logging in...")
        await page.goto("https://www.rentomojo.com/login", wait_until="domcontentloaded", timeout=20000)
        await _random_delay(1, 2)

        # Try email login
        await _human_type(page, "input[type='email'], input[name='email'], input[placeholder*='email']", creds["email"])
        await _random_delay(0.5, 1)
        await _human_type(page, "input[type='password'], input[name='password']", creds["password"])
        await _random_delay(0.5, 1)

        # Click login button
        login_btn = await page.query_selector("button[type='submit'], button:has-text('Login'), button:has-text('Sign In')")
        if login_btn:
            await login_btn.click()
            await page.wait_for_timeout(3000)

        # Step 2: Navigate to product search
        city_slug = city.lower().replace(' ', '-')
        search_url = f"https://www.rentomojo.com/{city_slug}/search?search={search_query.replace(' ', '+')}"
        await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
        await _random_delay(2, 4)

        # Find product cards and click the best match
        product_links = await page.query_selector_all("a[href*='/product/'], a[href*='/rent/']")
        best_link = None
        best_score = 0.0

        for link in product_links[:15]:
            text = await link.inner_text()
            text_clean = ' '.join(text.split())
            if not text_clean or len(text_clean) < 5:
                continue

            from app.services.compare_service import _score_product_card
            score = _score_product_card(text_clean, search_query)
            if score > best_score:
                best_score = score
                best_link = link
                breakdown.matched_product_name = text_clean[:80]

        if not best_link or best_score < 0.3:
            breakdown.error = f"No matching product found (best score: {best_score:.2f})"
            return breakdown

        breakdown.match_confidence = best_score

        # Step 3: Click into product detail page
        await best_link.click()
        await page.wait_for_timeout(3000)
        breakdown.source_url = page.url

        # Step 4: Select duration if dropdown/buttons exist
        duration_label = f"{duration_months}"
        dur_selectors = [
            f"button:has-text('{duration_months} month')",
            f"button:has-text('{duration_months}m')",
            f"[data-duration='{duration_months}']",
            f"label:has-text('{duration_months} month')",
        ]
        for sel in dur_selectors:
            try:
                dur_btn = await page.query_selector(sel)
                if dur_btn and await dur_btn.is_visible():
                    await dur_btn.click()
                    await _random_delay(1, 2)
                    break
            except Exception:
                continue

        # Step 5: Click 'Rent Now' or 'Add to Cart'
        cart_selectors = [
            "button:has-text('Rent Now')",
            "button:has-text('Add to Cart')",
            "button:has-text('Add To Cart')",
            "button:has-text('Subscribe')",
            "button:has-text('Book Now')",
            "[class*='rent-now']",
            "[class*='add-to-cart']",
        ]
        added_to_cart = False
        for sel in cart_selectors:
            try:
                btn = await page.query_selector(sel)
                if btn and await btn.is_visible():
                    await btn.click()
                    await _random_delay(2, 4)
                    added_to_cart = True
                    break
            except Exception:
                continue

        if not added_to_cart:
            breakdown.error = "Could not find 'Rent Now' or 'Add to Cart' button"
            return breakdown

        # Step 6: Navigate to cart/checkout
        cart_urls = [
            "https://www.rentomojo.com/cart",
            "https://www.rentomojo.com/checkout",
        ]
        for url in cart_urls:
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                await _random_delay(2, 3)
                body = await page.inner_text("body")
                if '₹' in body and len(body) > 200:
                    break
            except Exception:
                continue

        # Step 7: Extract billing breakdown
        checkout_text = await page.inner_text("body")
        breakdown.checkout_url = page.url

        billing = _parse_billing_from_text(checkout_text)
        breakdown.base_monthly_rent = billing.get('base_monthly_rent')
        breakdown.gst_amount = billing.get('gst_amount')
        breakdown.gst_pct = billing.get('gst_pct', 18.0)
        breakdown.security_deposit = billing.get('security_deposit')
        breakdown.refundable_deposit = billing.get('refundable_deposit')
        breakdown.delivery_fee = billing.get('delivery_fee')
        breakdown.insurance_fee = billing.get('insurance_fee')
        breakdown.installation_fee = billing.get('installation_fee')
        breakdown.platform_fee = billing.get('platform_fee')
        breakdown.first_month_total = billing.get('first_month_total')
        breakdown.monthly_ongoing = billing.get('monthly_ongoing')

        # Calculate monthly ongoing if not directly available
        if not breakdown.monthly_ongoing and breakdown.base_monthly_rent:
            gst = breakdown.gst_amount or (breakdown.base_monthly_rent * 0.18)
            insurance = breakdown.insurance_fee or 0
            breakdown.monthly_ongoing = breakdown.base_monthly_rent + gst + insurance

        # Calculate total contract value
        if breakdown.monthly_ongoing:
            one_time = (breakdown.security_deposit or 0) + (breakdown.delivery_fee or 0)
            breakdown.total_contract_value = (
                breakdown.monthly_ongoing * duration_months + one_time
            )

        breakdown.is_checkout_verified = bool(breakdown.base_monthly_rent or breakdown.first_month_total)

        # Step 8: Cart cleanup — remove item
        try:
            remove_btns = await page.query_selector_all(
                "button:has-text('Remove'), button:has-text('Delete'), "
                "[class*='remove'], [class*='delete'], [aria-label='Remove']"
            )
            for btn in remove_btns:
                if await btn.is_visible():
                    await btn.click()
                    await _random_delay(1, 2)
                    breakdown.cart_cleared = True
                    break
            
            if not breakdown.cart_cleared:
                # Try clicking a trash icon
                trash = await page.query_selector("svg[class*='trash'], [class*='trash'], [class*='bin']")
                if trash:
                    await trash.click()
                    await _random_delay(1, 2)
                    breakdown.cart_cleared = True
        except Exception as e:
            logger.warning(f"[rentomojo-checkout] Cart cleanup failed: {e}")

        logger.info(f"[rentomojo-checkout] Done. Monthly: ₹{breakdown.monthly_ongoing}, Verified: {breakdown.is_checkout_verified}")

    except Exception as e:
        breakdown.error = str(e)
        logger.error(f"[rentomojo-checkout] Failed: {e}")
    finally:
        await ctx.close()

    return breakdown


async def _checkout_scrape_furlenco(
    browser, product_name: str, search_query: str,
    duration_months: int, city: str, config: dict,
) -> BillingBreakdown:
    """Furlenco checkout flow:
    1. Login with email/password
    2. Category page → find product → click detail
    3. Select duration → add to cart
    4. Navigate to cart → extract billing
    5. Cleanup cart
    """
    breakdown = BillingBreakdown(
        competitor_slug="furlenco",
        competitor_name="Furlenco",
        product_name=product_name,
        duration_months=duration_months,
    )

    creds = CREDENTIALS["furlenco"]
    if not creds["email"] or not creds["password"]:
        breakdown.error = "No Furlenco credentials configured (set FURLENCO_EMAIL/PASS in .env)"
        return breakdown

    # Furlenco category mapping
    _CATEGORIES = {
        "microwave": "microwave-on-rent",
        "tv": "tv-on-rent",
        "washing": "washing-machine-on-rent",
        "fridge": "fridge-on-rent",
        "refrigerator": "fridge-on-rent",
        "ac": "ac-on-rent",
        "bed": "bed-on-rent",
        "sofa": "sofa-on-rent",
        "mattress": "mattress-on-rent",
        "wardrobe": "wardrobe-on-rent",
        "water purifier": "water-purifier-on-rent",
    }

    ctx = await _create_stealth_context(browser, PROXY_URL)
    page = await ctx.new_page()

    try:
        # Step 1: Login
        logger.info("[furlenco-checkout] Logging in...")
        await page.goto("https://www.furlenco.com", wait_until="domcontentloaded", timeout=20000)
        await _random_delay(1, 2)

        # Click login/menu icon
        login_triggers = [
            "a:has-text('Login')", "button:has-text('Login')",
            "a:has-text('Sign In')", "[class*='login']",
            "[class*='user-icon']", "[class*='profile']",
        ]
        for sel in login_triggers:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    await el.click()
                    await _random_delay(1, 2)
                    break
            except Exception:
                continue

        # Fill login form
        await _human_type(page, "input[type='email'], input[name='email'], input[type='tel']", creds["email"])
        await _random_delay(0.5, 1)
        await _human_type(page, "input[type='password'], input[name='password']", creds["password"])
        await _random_delay(0.5, 1)

        login_btn = await page.query_selector("button[type='submit'], button:has-text('Login'), button:has-text('Continue')")
        if login_btn:
            await login_btn.click()
            await page.wait_for_timeout(3000)

        # Step 2: Navigate to category/search page
        city_slug = city.lower().replace(' ', '-')
        query_lower = search_query.lower()
        category_slug = None
        for keyword, slug in _CATEGORIES.items():
            if keyword in query_lower:
                category_slug = slug
                break

        if category_slug:
            target_url = f"https://www.furlenco.com/{city_slug}/{category_slug}"
        else:
            target_url = f"https://www.furlenco.com/search/results?q={search_query.replace(' ', '+')}"

        await page.goto(target_url, wait_until="domcontentloaded", timeout=20000)
        await _random_delay(2, 4)

        # Step 3: Find and click the best matching product
        product_links = await page.query_selector_all("a[href*='/rent/products/']")
        best_link = None
        best_score = 0.0

        for link in product_links[:15]:
            text = await link.inner_text()
            text_clean = ' '.join(text.split())
            if not text_clean or len(text_clean) < 5:
                continue

            from app.services.compare_service import _score_product_card
            score = _score_product_card(text_clean, search_query)
            if score > best_score:
                best_score = score
                best_link = link
                breakdown.matched_product_name = text_clean[:80]

        if not best_link or best_score < 0.3:
            breakdown.error = f"No matching product found (best score: {best_score:.2f})"
            return breakdown

        breakdown.match_confidence = best_score
        await best_link.click()
        await page.wait_for_timeout(3000)
        breakdown.source_url = page.url

        # Step 4: Select duration and add to cart
        dur_selectors = [
            f"button:has-text('{duration_months} month')",
            f"button:has-text('{duration_months}m')",
            f"[data-tenure='{duration_months}']",
        ]
        for sel in dur_selectors:
            try:
                btn = await page.query_selector(sel)
                if btn and await btn.is_visible():
                    await btn.click()
                    await _random_delay(1, 2)
                    break
            except Exception:
                continue

        cart_selectors = [
            "button:has-text('Rent Now')",
            "button:has-text('Add to Cart')",
            "button:has-text('Subscribe')",
            "button:has-text('Book Now')",
        ]
        added = False
        for sel in cart_selectors:
            try:
                btn = await page.query_selector(sel)
                if btn and await btn.is_visible():
                    await btn.click()
                    await _random_delay(2, 4)
                    added = True
                    break
            except Exception:
                continue

        if not added:
            breakdown.error = "Could not add to cart"
            return breakdown

        # Step 5: Navigate to cart and extract billing
        await page.goto("https://www.furlenco.com/cart", wait_until="domcontentloaded", timeout=15000)
        await _random_delay(2, 3)

        checkout_text = await page.inner_text("body")
        breakdown.checkout_url = page.url

        billing = _parse_billing_from_text(checkout_text)
        breakdown.base_monthly_rent = billing.get('base_monthly_rent')
        breakdown.gst_amount = billing.get('gst_amount')
        breakdown.gst_pct = billing.get('gst_pct', 18.0)
        breakdown.security_deposit = billing.get('security_deposit')
        breakdown.refundable_deposit = billing.get('refundable_deposit')
        breakdown.delivery_fee = billing.get('delivery_fee')
        breakdown.insurance_fee = billing.get('insurance_fee')
        breakdown.installation_fee = billing.get('installation_fee')
        breakdown.platform_fee = billing.get('platform_fee')
        breakdown.first_month_total = billing.get('first_month_total')
        breakdown.monthly_ongoing = billing.get('monthly_ongoing')

        if not breakdown.monthly_ongoing and breakdown.base_monthly_rent:
            gst = breakdown.gst_amount or (breakdown.base_monthly_rent * 0.18)
            breakdown.monthly_ongoing = breakdown.base_monthly_rent + gst + (breakdown.insurance_fee or 0)

        if breakdown.monthly_ongoing:
            one_time = (breakdown.security_deposit or 0) + (breakdown.delivery_fee or 0)
            breakdown.total_contract_value = breakdown.monthly_ongoing * duration_months + one_time

        breakdown.is_checkout_verified = bool(breakdown.base_monthly_rent or breakdown.first_month_total)

        # Step 6: Cart cleanup
        try:
            remove_btns = await page.query_selector_all(
                "button:has-text('Remove'), [class*='remove'], [class*='delete'], "
                "[aria-label='Remove'], button:has-text('×')"
            )
            for btn in remove_btns:
                if await btn.is_visible():
                    await btn.click()
                    await _random_delay(1, 2)
                    breakdown.cart_cleared = True
                    break
        except Exception as e:
            logger.warning(f"[furlenco-checkout] Cart cleanup failed: {e}")

        logger.info(f"[furlenco-checkout] Done. Monthly: ₹{breakdown.monthly_ongoing}, Verified: {breakdown.is_checkout_verified}")

    except Exception as e:
        breakdown.error = str(e)
        logger.error(f"[furlenco-checkout] Failed: {e}")
    finally:
        await ctx.close()

    return breakdown


async def _checkout_scrape_rentickle(
    browser, product_name: str, search_query: str,
    duration_months: int, city: str, config: dict,
) -> BillingBreakdown:
    """Rentickle checkout flow."""
    breakdown = BillingBreakdown(
        competitor_slug="rentickle",
        competitor_name="Rentickle",
        product_name=product_name,
        duration_months=duration_months,
    )

    creds = CREDENTIALS["rentickle"]
    if not creds["email"] or not creds["password"]:
        breakdown.error = "No Rentickle credentials configured (set RENTICKLE_EMAIL/PASS in .env)"
        return breakdown

    ctx = await _create_stealth_context(browser, PROXY_URL)
    page = await ctx.new_page()

    try:
        # Step 1: Login
        logger.info("[rentickle-checkout] Logging in...")
        await page.goto("https://www.rentickle.com/customer/account/login", wait_until="domcontentloaded", timeout=20000)
        await _random_delay(1, 2)

        await _human_type(page, "input[name='login[username]'], input[type='email']", creds["email"])
        await _random_delay(0.5, 1)
        await _human_type(page, "input[name='login[password]'], input[type='password']", creds["password"])
        await _random_delay(0.5, 1)

        login_btn = await page.query_selector("button[type='submit'], button:has-text('Sign In'), button:has-text('Login')")
        if login_btn:
            await login_btn.click()
            await page.wait_for_timeout(3000)

        # Step 2: Search for product
        city_slug = city.lower()
        # Use simple keyword for Rentickle search
        simple_query = search_query.split()[0] if search_query else product_name.split()[0]
        search_url = f"https://www.rentickle.com/{city_slug}/catalogsearch/result?q={simple_query}"
        await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
        await _random_delay(2, 4)

        # Step 3: Find and click product
        product_links = await page.query_selector_all("a[href*='/product/'], a.product-item-link, [class*='product'] a")
        best_link = None
        best_score = 0.0

        for link in product_links[:15]:
            text = await link.inner_text()
            text_clean = ' '.join(text.split())
            if not text_clean or len(text_clean) < 5:
                continue

            from app.services.compare_service import _score_product_card
            score = _score_product_card(text_clean, search_query)
            if score > best_score:
                best_score = score
                best_link = link
                breakdown.matched_product_name = text_clean[:80]

        if not best_link or best_score < 0.3:
            breakdown.error = f"No matching product found (best score: {best_score:.2f})"
            return breakdown

        breakdown.match_confidence = best_score
        await best_link.click()
        await page.wait_for_timeout(3000)
        breakdown.source_url = page.url

        # Step 4: Select duration & add to cart
        dur_selectors = [
            f"option:has-text('{duration_months} month')",
            f"button:has-text('{duration_months} month')",
            f"select[name*='duration'] option[value='{duration_months}']",
        ]
        for sel in dur_selectors:
            try:
                opt = await page.query_selector(sel)
                if opt:
                    await opt.click()
                    await _random_delay(1, 2)
                    break
            except Exception:
                continue

        cart_btn = await page.query_selector(
            "button:has-text('Add to Cart'), button:has-text('Rent Now'), button[title='Add to Cart']"
        )
        if cart_btn:
            await cart_btn.click()
            await _random_delay(2, 4)
        else:
            breakdown.error = "Could not find Add to Cart button"
            return breakdown

        # Step 5: Go to cart/checkout
        await page.goto("https://www.rentickle.com/checkout/cart/", wait_until="domcontentloaded", timeout=15000)
        await _random_delay(2, 3)

        checkout_text = await page.inner_text("body")
        breakdown.checkout_url = page.url

        billing = _parse_billing_from_text(checkout_text)
        breakdown.base_monthly_rent = billing.get('base_monthly_rent')
        breakdown.gst_amount = billing.get('gst_amount')
        breakdown.security_deposit = billing.get('security_deposit')
        breakdown.delivery_fee = billing.get('delivery_fee')
        breakdown.insurance_fee = billing.get('insurance_fee')
        breakdown.first_month_total = billing.get('first_month_total')
        breakdown.monthly_ongoing = billing.get('monthly_ongoing')

        if not breakdown.monthly_ongoing and breakdown.base_monthly_rent:
            gst = breakdown.gst_amount or (breakdown.base_monthly_rent * 0.18)
            breakdown.monthly_ongoing = breakdown.base_monthly_rent + gst

        if breakdown.monthly_ongoing:
            one_time = (breakdown.security_deposit or 0) + (breakdown.delivery_fee or 0)
            breakdown.total_contract_value = breakdown.monthly_ongoing * duration_months + one_time

        breakdown.is_checkout_verified = bool(breakdown.base_monthly_rent or breakdown.first_month_total)

        # Step 6: Cart cleanup
        try:
            remove_btn = await page.query_selector(
                "a:has-text('Remove'), button:has-text('Remove'), a[title='Remove item'], "
                "[class*='remove'], a.action-delete"
            )
            if remove_btn:
                await remove_btn.click()
                await _random_delay(1, 2)
                breakdown.cart_cleared = True
        except Exception as e:
            logger.warning(f"[rentickle-checkout] Cart cleanup failed: {e}")

        logger.info(f"[rentickle-checkout] Done. Monthly: ₹{breakdown.monthly_ongoing}")

    except Exception as e:
        breakdown.error = str(e)
        logger.error(f"[rentickle-checkout] Failed: {e}")
    finally:
        await ctx.close()

    return breakdown


async def _checkout_scrape_cityfurnish(
    browser, product_name: str, search_query: str,
    duration_months: int, city: str, config: dict,
) -> BillingBreakdown:
    """CityFurnish checkout flow."""
    breakdown = BillingBreakdown(
        competitor_slug="cityfurnish",
        competitor_name="CityFurnish",
        product_name=product_name,
        duration_months=duration_months,
    )

    creds = CREDENTIALS["cityfurnish"]
    if not creds["email"] or not creds["password"]:
        breakdown.error = "No CityFurnish credentials configured (set CITYFURNISH_EMAIL/PASS in .env)"
        return breakdown

    ctx = await _create_stealth_context(browser, PROXY_URL)
    page = await ctx.new_page()

    try:
        # Step 1: Login
        logger.info("[cityfurnish-checkout] Logging in...")
        await page.goto("https://cityfurnish.com/login", wait_until="domcontentloaded", timeout=20000)
        await _random_delay(1, 2)

        await _human_type(page, "input[type='email'], input[name='email'], input[type='tel']", creds["email"])
        await _random_delay(0.5, 1)
        await _human_type(page, "input[type='password'], input[name='password']", creds["password"])
        await _random_delay(0.5, 1)

        login_btn = await page.query_selector("button[type='submit'], button:has-text('Login'), button:has-text('Sign In')")
        if login_btn:
            await login_btn.click()
            await page.wait_for_timeout(3000)

        # Step 2: Navigate to category or search
        city_slug = city.lower()
        _CF_CATEGORIES = {
            "tv": "tv-rentals",
            "fridge": "fridge-rentals",
            "refrigerator": "fridge-rentals",
            "washing": "washing-machine-rentals",
            "microwave": "microwave-rentals",
            "ac": "ac-rentals",
            "bed": "bed-rentals",
            "sofa": "sofa-rentals",
            "table": "table-rentals",
        }

        query_lower = search_query.lower()
        cat_slug = None
        for keyword, slug in _CF_CATEGORIES.items():
            if keyword in query_lower:
                cat_slug = slug
                break

        if cat_slug:
            target_url = f"https://cityfurnish.com/{city_slug}/{cat_slug}"
        else:
            target_url = f"https://cityfurnish.com/search/{search_query.replace(' ', '+')}"

        await page.goto(target_url, wait_until="domcontentloaded", timeout=20000)
        await _random_delay(2, 4)

        # Step 3: Find and click product
        product_links = await page.query_selector_all(
            "a[href*='/product/'], a[href*='rental'], [class*='product'] a, [class*='card'] a"
        )
        best_link = None
        best_score = 0.0

        for link in product_links[:15]:
            text = await link.inner_text()
            text_clean = ' '.join(text.split())
            if not text_clean or len(text_clean) < 5:
                continue

            from app.services.compare_service import _score_product_card
            score = _score_product_card(text_clean, search_query)
            if score > best_score:
                best_score = score
                best_link = link
                breakdown.matched_product_name = text_clean[:80]

        if not best_link or best_score < 0.3:
            breakdown.error = f"No matching product found (best score: {best_score:.2f})"
            return breakdown

        breakdown.match_confidence = best_score
        await best_link.click()
        await page.wait_for_timeout(3000)
        breakdown.source_url = page.url

        # Step 4: Select duration and add to cart
        dur_selectors = [
            f"button:has-text('{duration_months} month')",
            f"[data-month='{duration_months}']",
            f"label:has-text('{duration_months}')",
        ]
        for sel in dur_selectors:
            try:
                btn = await page.query_selector(sel)
                if btn and await btn.is_visible():
                    await btn.click()
                    await _random_delay(1, 2)
                    break
            except Exception:
                continue

        cart_btn = await page.query_selector(
            "button:has-text('Add to Cart'), button:has-text('Book Now'), "
            "button:has-text('Rent Now'), [class*='add-to-cart']"
        )
        if cart_btn:
            await cart_btn.click()
            await _random_delay(2, 4)
        else:
            breakdown.error = "Could not find Add to Cart"
            return breakdown

        # Step 5: Go to cart and extract billing
        await page.goto("https://cityfurnish.com/cart", wait_until="domcontentloaded", timeout=15000)
        await _random_delay(2, 3)

        checkout_text = await page.inner_text("body")
        breakdown.checkout_url = page.url

        billing = _parse_billing_from_text(checkout_text)
        breakdown.base_monthly_rent = billing.get('base_monthly_rent')
        breakdown.gst_amount = billing.get('gst_amount')
        breakdown.security_deposit = billing.get('security_deposit')
        breakdown.delivery_fee = billing.get('delivery_fee')
        breakdown.insurance_fee = billing.get('insurance_fee')
        breakdown.first_month_total = billing.get('first_month_total')
        breakdown.monthly_ongoing = billing.get('monthly_ongoing')

        if not breakdown.monthly_ongoing and breakdown.base_monthly_rent:
            gst = breakdown.gst_amount or (breakdown.base_monthly_rent * 0.18)
            breakdown.monthly_ongoing = breakdown.base_monthly_rent + gst

        if breakdown.monthly_ongoing:
            one_time = (breakdown.security_deposit or 0) + (breakdown.delivery_fee or 0)
            breakdown.total_contract_value = breakdown.monthly_ongoing * duration_months + one_time

        breakdown.is_checkout_verified = bool(breakdown.base_monthly_rent or breakdown.first_month_total)

        # Step 6: Cart cleanup
        try:
            remove_btn = await page.query_selector(
                "button:has-text('Remove'), [class*='remove'], a:has-text('Remove'), "
                "[class*='delete'], button:has-text('×')"
            )
            if remove_btn:
                await remove_btn.click()
                await _random_delay(1, 2)
                breakdown.cart_cleared = True
        except Exception as e:
            logger.warning(f"[cityfurnish-checkout] Cart cleanup failed: {e}")

        logger.info(f"[cityfurnish-checkout] Done. Monthly: ₹{breakdown.monthly_ongoing}")

    except Exception as e:
        breakdown.error = str(e)
        logger.error(f"[cityfurnish-checkout] Failed: {e}")
    finally:
        await ctx.close()

    return breakdown


# ═══════════════════════════════════════════════════════════
# CHECKOUT SCRAPERS MAP
# ═══════════════════════════════════════════════════════════

_CHECKOUT_SCRAPERS = {
    "rentomojo": _checkout_scrape_rentomojo,
    "furlenco": _checkout_scrape_furlenco,
    "rentickle": _checkout_scrape_rentickle,
    "cityfurnish": _checkout_scrape_cityfurnish,
}


# ═══════════════════════════════════════════════════════════
# ORCHESTRATORS
# ═══════════════════════════════════════════════════════════

async def run_checkout_comparison(
    product_id: int, duration_months: int, city: str = "Delhi",
) -> dict:
    """Run checkout-verified comparison for a single product across all competitors.
    
    Returns a dict with full billing breakdowns from each competitor's
    cart/checkout page, including hidden charges.
    """
    import uuid
    from app.data.products import id_to_name
    from app.data.competitor_synonyms import COMPETITOR_PRODUCT_MAP
    from app.services.compare_service import calculate_rent

    if product_id not in id_to_name:
        raise ValueError(f"Unknown product_id: {product_id}")

    product_name = id_to_name[product_id]
    rb_monthly = calculate_rent(product_id, duration_months, "months")
    comparison_id = str(uuid.uuid4())

    logger.info(f"[checkout-{comparison_id}] Starting checkout comparison: {product_name} | {duration_months}mo")

    competitors = ["rentomojo", "furlenco", "rentickle", "cityfurnish"]
    breakdowns = {}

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

            for slug in competitors:
                config = {}
                if product_id in COMPETITOR_PRODUCT_MAP:
                    config = COMPETITOR_PRODUCT_MAP[product_id].get(slug, {})

                search_query = config.get("search_query", product_name.lower())

                if slug in _CHECKOUT_SCRAPERS:
                    try:
                        bd = await _CHECKOUT_SCRAPERS[slug](
                            browser, product_name, search_query,
                            duration_months, city, config,
                        )
                        breakdowns[slug] = bd
                    except Exception as e:
                        breakdowns[slug] = BillingBreakdown(
                            competitor_slug=slug,
                            competitor_name=slug.title(),
                            product_name=product_name,
                            duration_months=duration_months,
                            error=str(e),
                        )

            await browser.close()

    except ImportError:
        logger.error("Playwright not installed")
        for slug in competitors:
            breakdowns[slug] = BillingBreakdown(
                competitor_slug=slug,
                competitor_name=slug.title(),
                product_name=product_name,
                duration_months=duration_months,
                error="Playwright not installed",
            )

    # Build result
    competitor_totals = {}
    for slug, bd in breakdowns.items():
        if bd.monthly_ongoing:
            competitor_totals[slug] = bd.monthly_ongoing

    # Rank RentBasket
    all_prices = [("rentbasket", rb_monthly)] + [(s, p) for s, p in competitor_totals.items()]
    all_prices.sort(key=lambda x: x[1])
    rb_rank = next((i + 1 for i, (s, _) in enumerate(all_prices) if s == "rentbasket"), len(all_prices))

    cheapest = all_prices[0][0] if all_prices else None

    return {
        "comparison_id": comparison_id,
        "product_id": product_id,
        "product_name": product_name,
        "duration_months": duration_months,
        "rentbasket_monthly": rb_monthly,
        "rentbasket_rank": rb_rank,
        "cheapest_competitor": cheapest,
        "breakdowns": {slug: bd.to_dict() for slug, bd in breakdowns.items()},
        "competitor_totals": competitor_totals,
    }


async def run_cart_comparison(
    items: list[dict], city: str = "Delhi",
) -> CartComparisonResult:
    """Run checkout-verified comparison for MULTIPLE products.
    
    items = [
        {"product_id": 11, "duration_months": 12},
        {"product_id": 16, "duration_months": 12},
    ]
    """
    import uuid
    from app.data.products import id_to_name
    from app.services.compare_service import calculate_rent

    comparison_id = str(uuid.uuid4())
    
    # Calculate RentBasket totals
    rb_total = 0
    item_details = []
    for item in items:
        pid = item["product_id"]
        dur = item["duration_months"]
        if pid not in id_to_name:
            continue
        name = id_to_name[pid]
        price = calculate_rent(pid, dur, "months")
        rb_total += price
        item_details.append({"product_id": pid, "product_name": name, "duration_months": dur})

    # Run checkout comparison for each item
    competitor_carts: dict[str, list[BillingBreakdown]] = {
        "rentomojo": [], "furlenco": [], "rentickle": [], "cityfurnish": [],
    }
    
    for item in items:
        result = await run_checkout_comparison(
            item["product_id"], item["duration_months"], city
        )
        for slug in competitor_carts:
            bd_dict = result["breakdowns"].get(slug, {})
            bd = BillingBreakdown(**{k: v for k, v in bd_dict.items() if k in BillingBreakdown.__dataclass_fields__})
            competitor_carts[slug].append(bd)

    # Calculate totals per competitor
    competitor_totals = {}
    for slug, bds in competitor_carts.items():
        total = sum(bd.monthly_ongoing or 0 for bd in bds)
        if total > 0:
            competitor_totals[slug] = total

    # Rank
    all_totals = [("rentbasket", rb_total)] + [(s, t) for s, t in competitor_totals.items()]
    all_totals.sort(key=lambda x: x[1])
    rb_rank = next((i + 1 for i, (s, _) in enumerate(all_totals) if s == "rentbasket"), len(all_totals))
    cheapest = all_totals[0][0] if all_totals else None

    return CartComparisonResult(
        comparison_id=comparison_id,
        items=item_details,
        rentbasket_total=rb_total,
        competitor_carts={s: [b.to_dict() for b in bds] for s, bds in competitor_carts.items()},
        competitor_totals=competitor_totals,
        cheapest_competitor=cheapest,
        rentbasket_rank=rb_rank,
    )
