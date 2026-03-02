"""Seed data — pre-register the 4 competitors and pc_products."""

from app.database import AsyncSessionLocal
from app.models.competitor import Competitor
from app.models.pc_product import PCProduct
from sqlalchemy import select


COMPETITORS = [
    {
        "name": "Rentomojo",
        "url": "https://www.rentomojo.com/furniture",
        "platform": "web",
        "frequency_mins": 60,
        "duration_plans": [3, 6, 12, 24],
    },
    {
        "name": "Furlenco",
        "url": "https://www.furlenco.com/furniture",
        "platform": "web",
        "frequency_mins": 60,
        "duration_plans": [3, 6, 12, 24],
    },
    {
        "name": "Rentickle",
        "url": "https://www.rentickle.com/furniture-on-rent",
        "platform": "web",
        "frequency_mins": 60,
        "duration_plans": [3, 6, 12, 24],
    },
    {
        "name": "CityFurnish",
        "url": "https://www.cityfurnish.com/furniture-on-rent",
        "platform": "web",
        "frequency_mins": 60,
        "duration_plans": [3, 6, 12, 24],
    },
]


async def seed_competitors():
    """Insert default competitors if table is empty."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Competitor).limit(1))
        if result.scalar_one_or_none() is not None:
            print("ℹ️  Competitors already seeded, skipping.")
            return

        for comp_data in COMPETITORS:
            db.add(Competitor(**comp_data))
        await db.commit()
        print(f"✅ Seeded {len(COMPETITORS)} competitors: {', '.join(c['name'] for c in COMPETITORS)}")


async def seed_pc_products():
    """Insert RentBasket products into pc_products if table is empty."""
    from app.data.products import id_to_name
    from app.data.competitor_synonyms import is_product_trackable

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(PCProduct).limit(1))
        if result.scalar_one_or_none() is not None:
            print("ℹ️  pc_products already seeded, skipping.")
            return

        # Category inference
        def _cat(name: str) -> str:
            n = name.lower()
            if "sofa" in n or "puffy" in n: return "sofa"
            if "bed" in n: return "bed"
            if "mattress" in n: return "mattress"
            if "fridge" in n or "refrigerator" in n: return "fridge"
            if "washing" in n: return "washing machine"
            if "ac" in n or "air conditioner" in n: return "ac"
            if "tv" in n or "led" in n: return "tv"
            if "geyser" in n: return "geyser"
            if "inverter" in n: return "inverter"
            if "dining" in n: return "dining table"
            if "table" in n: return "table"
            if "chair" in n: return "study"
            if "purifier" in n: return "water purifier"
            if "microwave" in n: return "microwave"
            if "chimney" in n: return "chimney"
            if "gas stove" in n or "burner" in n: return "gas stove"
            if "shelf" in n or "rack" in n: return "storage"
            if "dressing" in n: return "furniture"
            return "other"

        count = 0
        for pid, name in id_to_name.items():
            db.add(PCProduct(
                id=pid,
                name=name,
                category=_cat(name),
                is_trackable=is_product_trackable(pid),
            ))
            count += 1

        await db.commit()
        print(f"✅ Seeded {count} pc_products")
