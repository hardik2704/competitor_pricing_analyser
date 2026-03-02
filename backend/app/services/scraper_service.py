"""Surface price scraper service — Playwright + BeautifulSoup."""

import asyncio
import random
from datetime import datetime
from typing import Optional

from app.database import AsyncSessionLocal
from app.models.surface_price import SurfacePrice
from app.models.price_change import PriceChange


class ScraperService:
    """Manages surface price scraping for all competitors."""

    def __init__(self):
        self._status = {
            "is_running": False,
            "last_run": None,
            "last_result": None,
            "current_competitor": None,
        }

    def get_status(self) -> dict:
        return self._status

    async def scrape_all(self, competitors: list[tuple[int, str, str]]):
        """
        Scrape surface prices for all given competitors.
        competitors: list of (id, name, url) tuples
        """
        self._status["is_running"] = True
        self._status["last_run"] = datetime.utcnow().isoformat()
        results = []

        for comp_id, comp_name, comp_url in competitors:
            self._status["current_competitor"] = comp_name
            try:
                prices = await self._scrape_competitor(comp_id, comp_name, comp_url)
                results.append({"competitor": comp_name, "products": len(prices), "status": "success"})
            except Exception as e:
                results.append({"competitor": comp_name, "products": 0, "status": f"error: {str(e)}"})

        self._status["is_running"] = False
        self._status["current_competitor"] = None
        self._status["last_result"] = results
        return results

    async def _scrape_competitor(
        self, competitor_id: int, name: str, url: str
    ) -> list[dict]:
        """
        Scrape a single competitor's product pages.

        In development mode: uses realistic mock data.
        In production: uses Playwright + BeautifulSoup for real scraping.
        """
        from app.config import settings

        # In dev mode, always use mock data (no real scraping)
        if settings.app_env == "development":
            print(f"🔧 Dev mode — using mock data for {name}")
            return await self._mock_scrape(competitor_id, name)

        # Production: real scraping
        configs = self._get_scraper_config(name.lower())
        scraped_prices = []

        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    viewport={"width": 1366, "height": 768},
                    user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0.0.0 Safari/537.36",
                    locale="en-IN",
                    timezone_id="Asia/Kolkata",
                )
                page = await context.new_page()

                # Navigate to main catalog/listing page
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(random.uniform(2, 4))

                # Get page content for parsing
                content = await page.content()

                from bs4 import BeautifulSoup
                soup = BeautifulSoup(content, "lxml")

                # Extract product listings using competitor-specific selectors
                products = self._extract_products(soup, configs)

                # Store each product price
                async with AsyncSessionLocal() as db:
                    for product in products:
                        # Check for price changes vs last known price
                        await self._detect_price_change(
                            db, competitor_id, product["name"], product["price"]
                        )

                        price_record = SurfacePrice(
                            competitor_id=competitor_id,
                            product_name=product["name"],
                            product_url=product.get("url"),
                            category=product.get("category"),
                            listed_price=product["price"],
                            rental_duration_months=product.get("duration"),
                            city="Delhi",
                            scrape_status="success",
                        )
                        db.add(price_record)
                        scraped_prices.append(product)

                    await db.commit()

                await browser.close()

        except ImportError:
            # Playwright not installed — use mock data for development
            print(f"⚠️ Playwright not installed. Using mock data for {name}.")
            scraped_prices = await self._mock_scrape(competitor_id, name)

        except Exception as e:
            print(f"❌ Scraper error for {name}: {e}")
            # Store failed attempt
            async with AsyncSessionLocal() as db:
                price_record = SurfacePrice(
                    competitor_id=competitor_id,
                    product_name="SCRAPE_FAILED",
                    listed_price=0,
                    scrape_status=f"failed: {str(e)[:200]}",
                )
                db.add(price_record)
                await db.commit()

        return scraped_prices

    def _get_scraper_config(self, competitor_name: str) -> dict:
        """Get competitor-specific scraping configuration."""
        configs = {
            "rentomojo": {
                "product_selector": ".product-card, .product-item",
                "name_selector": ".product-name, .title, h3",
                "price_selector": ".price, .rent-price, .monthly-rent",
                "url_selector": "a[href*='product'], a[href*='furniture']",
                "category_map": {"sofa": "sofa", "bed": "bed", "table": "table"},
            },
            "furlenco": {
                "product_selector": ".product-card, .furniture-item",
                "name_selector": ".product-title, .name, h3",
                "price_selector": ".price, .rent, .monthly",
                "url_selector": "a[href*='rent'], a[href*='product']",
                "category_map": {},
            },
            "rentickle": {
                "product_selector": ".product-listing, .item-card",
                "name_selector": ".product-name, .title",
                "price_selector": ".price, .rent-price",
                "url_selector": "a[href*='product']",
                "category_map": {},
            },
            "cityfurnish": {
                "product_selector": ".product-card, .item",
                "name_selector": ".product-name, .title, h4",
                "price_selector": ".price, .rent",
                "url_selector": "a[href*='product'], a[href*='rent']",
                "category_map": {},
            },
        }

        # Find matching config
        for key, config in configs.items():
            if key in competitor_name:
                return config

        # Default generic config
        return {
            "product_selector": ".product-card, .product-item, .item-card",
            "name_selector": ".product-name, .title, h3, h4",
            "price_selector": ".price, .rent, .cost",
            "url_selector": "a[href*='product']",
            "category_map": {},
        }

    def _extract_products(self, soup, config: dict) -> list[dict]:
        """Extract product data from parsed HTML."""
        import re
        products = []

        cards = soup.select(config["product_selector"])
        for card in cards[:20]:  # Limit to 20 products per page
            try:
                # Name
                name_el = card.select_one(config["name_selector"])
                name = name_el.get_text(strip=True) if name_el else None

                # Price
                price_el = card.select_one(config["price_selector"])
                price_text = price_el.get_text(strip=True) if price_el else ""
                price_match = re.search(r'[\d,]+', price_text.replace(',', ''))
                price = float(price_match.group()) if price_match else None

                # URL
                url_el = card.select_one(config["url_selector"])
                url = url_el.get("href") if url_el else None

                if name and price and price > 0:
                    products.append({
                        "name": name,
                        "price": price,
                        "url": url,
                        "category": self._detect_category(name),
                    })
            except Exception:
                continue

        return products

    def _detect_category(self, product_name: str) -> Optional[str]:
        """Simple keyword-based category detection."""
        name_lower = product_name.lower()
        categories = {
            "sofa": ["sofa", "couch", "settee", "chester", "loveseat"],
            "bed": ["bed", "cot", "mattress", "divan"],
            "table": ["table", "desk", "dining"],
            "chair": ["chair", "recliner", "office chair"],
            "wardrobe": ["wardrobe", "closet", "cupboard", "almirah"],
            "appliance": ["fridge", "refrigerator", "washing", "ac", "air conditioner", "microwave"],
            "package": ["combo", "package", "bundle", "set"],
        }
        for category, keywords in categories.items():
            if any(kw in name_lower for kw in keywords):
                return category
        return "other"

    async def _detect_price_change(
        self, db, competitor_id: int, product_name: str, new_price: float
    ):
        """Check if price changed vs last known price and log it."""
        from sqlalchemy import select, desc

        result = await db.execute(
            select(SurfacePrice)
            .where(SurfacePrice.competitor_id == competitor_id)
            .where(SurfacePrice.product_name == product_name)
            .order_by(desc(SurfacePrice.scraped_at))
            .limit(1)
        )
        last_price = result.scalar_one_or_none()

        if last_price and last_price.listed_price != new_price and last_price.listed_price > 0:
            delta_pct = ((new_price - last_price.listed_price) / last_price.listed_price) * 100
            change = PriceChange(
                competitor_id=competitor_id,
                product_name=product_name,
                change_type="surface",
                old_value=last_price.listed_price,
                new_value=new_price,
                delta_pct=round(delta_pct, 2),
            )
            db.add(change)

    async def _mock_scrape(self, competitor_id: int, name: str) -> list[dict]:
        """Generate realistic mock data for development without Playwright."""
        import random

        mock_products = {
            "rentomojo": [
                {"name": "Chester 3-Seater Fabric Sofa", "price": 1299, "category": "sofa"},
                {"name": "Trident Queen Size Bed", "price": 1499, "category": "bed"},
                {"name": "Oslo 6-Seater Dining Set", "price": 1899, "category": "table"},
                {"name": "Helios Recliner Chair", "price": 999, "category": "chair"},
                {"name": "Metro 3-Door Wardrobe", "price": 899, "category": "wardrobe"},
                {"name": "Samsung 253L Refrigerator", "price": 799, "category": "appliance"},
                {"name": "LG 7kg Front Load Washer", "price": 699, "category": "appliance"},
                {"name": "Studio Apartment Combo", "price": 2499, "category": "package"},
            ],
            "furlenco": [
                {"name": "3 Seat Living Room Sofa", "price": 1349, "category": "sofa"},
                {"name": "Queen Bed with Storage", "price": 1599, "category": "bed"},
                {"name": "4-Seater Dining Table", "price": 1199, "category": "table"},
                {"name": "Ergonomic Office Chair", "price": 899, "category": "chair"},
                {"name": "Sliding Door Wardrobe", "price": 999, "category": "wardrobe"},
                {"name": "Haier Mini Fridge", "price": 599, "category": "appliance"},
                {"name": "1BHK Furniture Package", "price": 3499, "category": "package"},
            ],
            "rentickle": [
                {"name": "3S Royal Fabric Sofa", "price": 1199, "category": "sofa"},
                {"name": "King Size Platform Bed", "price": 1699, "category": "bed"},
                {"name": "Study Desk with Drawers", "price": 599, "category": "table"},
                {"name": "Visitor Chair Set of 2", "price": 499, "category": "chair"},
                {"name": "2-Door Metal Wardrobe", "price": 699, "category": "wardrobe"},
                {"name": "Whirlpool 190L Fridge", "price": 649, "category": "appliance"},
            ],
            "cityfurnish": [
                {"name": "Triton 3-Seater Sofa", "price": 1149, "category": "sofa"},
                {"name": "Monarch Queen Bed", "price": 1399, "category": "bed"},
                {"name": "6-Seater Glass Dining Set", "price": 1599, "category": "table"},
                {"name": "Executive Office Chair", "price": 749, "category": "chair"},
                {"name": "3-Door Wooden Wardrobe", "price": 849, "category": "wardrobe"},
                {"name": "LG 260L Refrigerator", "price": 749, "category": "appliance"},
                {"name": "Bachelor Pad Combo", "price": 1999, "category": "package"},
            ],
        }

        # Find matching mock data
        products = []
        for key, data in mock_products.items():
            if key in name.lower():
                products = data
                break

        if not products:
            products = mock_products.get("rentomojo", [])

        # Add slight price variation for realism
        varied_products = []
        async with AsyncSessionLocal() as db:
            for prod in products:
                variation = random.uniform(-0.03, 0.03)  # ±3%
                price = round(prod["price"] * (1 + variation))

                await self._detect_price_change(db, competitor_id, prod["name"], price)

                record = SurfacePrice(
                    competitor_id=competitor_id,
                    product_name=prod["name"],
                    category=prod["category"],
                    listed_price=price,
                    city="Delhi",
                    scrape_status="mock",
                )
                db.add(record)
                varied_products.append({**prod, "price": price})

            await db.commit()

        return varied_products


# Singleton
scraper_service = ScraperService()
