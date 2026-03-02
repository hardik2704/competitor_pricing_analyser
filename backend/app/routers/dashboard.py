"""Dashboard aggregate endpoints — KPIs, competitor cards, comparison matrix."""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import select, func, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.competitor import Competitor
from app.models.surface_price import SurfacePrice
from app.models.checkout_snapshot import CheckoutSnapshot
from app.models.price_change import PriceChange
from app.models.alert import Alert
from app.schemas.schemas import (
    DashboardKPIs,
    CompetitorCardData,
    CompetitorResponse,
    SurfacePriceResponse,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/kpis", response_model=DashboardKPIs)
async def get_dashboard_kpis(db: AsyncSession = Depends(get_db)):
    """Get top-level KPI metrics for the dashboard."""
    # Total active competitors
    comp_count = await db.execute(
        select(func.count(Competitor.id)).where(Competitor.active == True)
    )
    total_competitors = comp_count.scalar() or 0

    # Total unique products tracked
    prod_count = await db.execute(
        select(func.count(distinct(SurfacePrice.product_name)))
    )
    total_products = prod_count.scalar() or 0

    # Cheapest surface price today
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    cheapest_query = await db.execute(
        select(SurfacePrice)
        .where(SurfacePrice.scraped_at >= today)
        .order_by(SurfacePrice.listed_price.asc())
        .limit(1)
    )
    cheapest = cheapest_query.scalar_one_or_none()

    cheapest_price = None
    cheapest_competitor_name = None
    if cheapest:
        cheapest_price = cheapest.listed_price
        comp = await db.execute(
            select(Competitor.name).where(Competitor.id == cheapest.competitor_id)
        )
        cheapest_competitor_name = comp.scalar()

    # Average price across market
    avg_query = await db.execute(
        select(func.avg(SurfacePrice.listed_price))
        .where(SurfacePrice.scraped_at >= today)
    )
    avg_price = avg_query.scalar()

    # Price changes today
    changes_count = await db.execute(
        select(func.count(PriceChange.id))
        .where(PriceChange.detected_at >= today)
    )
    total_changes = changes_count.scalar() or 0

    # Active alerts (not dismissed)
    alerts_count = await db.execute(
        select(func.count(Alert.id)).where(Alert.dismissed_at == None)
    )
    active_alerts = alerts_count.scalar() or 0

    return DashboardKPIs(
        total_competitors=total_competitors,
        total_products_tracked=total_products,
        cheapest_surface_price=cheapest_price,
        cheapest_competitor=cheapest_competitor_name,
        avg_price_across_market=round(avg_price, 2) if avg_price else None,
        total_price_changes_today=total_changes,
        active_alerts=active_alerts,
    )


@router.get("/competitor-cards", response_model=list[CompetitorCardData])
async def get_competitor_cards(db: AsyncSession = Depends(get_db)):
    """Get summary card data for each active competitor."""
    result = await db.execute(
        select(Competitor).where(Competitor.active == True).order_by(Competitor.name)
    )
    competitors = result.scalars().all()

    cards = []
    for comp in competitors:
        # Get latest surface prices for this competitor
        prices_query = await db.execute(
            select(SurfacePrice)
            .where(SurfacePrice.competitor_id == comp.id)
            .order_by(SurfacePrice.scraped_at.desc())
            .limit(10)
        )
        prices = prices_query.scalars().all()

        # Aggregate stats
        price_values = [p.listed_price for p in prices if p.listed_price]
        avg_s = round(sum(price_values) / len(price_values), 2) if price_values else None
        min_s = min(price_values) if price_values else None
        max_s = max(price_values) if price_values else None

        # Count unique products
        prod_count_query = await db.execute(
            select(func.count(distinct(SurfacePrice.product_name)))
            .where(SurfacePrice.competitor_id == comp.id)
        )
        prod_count = prod_count_query.scalar() or 0

        # Latest checkout average
        checkout_query = await db.execute(
            select(func.avg(CheckoutSnapshot.total_monthly_ongoing))
            .where(CheckoutSnapshot.competitor_id == comp.id)
        )
        avg_checkout = checkout_query.scalar()

        # Checkout gap %
        gap_pct = None
        if avg_s and avg_checkout:
            gap_pct = round((avg_checkout - avg_s) / avg_s * 100, 1)

        cards.append(CompetitorCardData(
            competitor=CompetitorResponse.model_validate(comp),
            product_count=prod_count,
            avg_surface_price=avg_s,
            min_surface_price=min_s,
            max_surface_price=max_s,
            avg_checkout_price=round(avg_checkout, 2) if avg_checkout else None,
            checkout_gap_pct=gap_pct,
            last_scraped=prices[0].scraped_at if prices else None,
            latest_prices=[SurfacePriceResponse.model_validate(p) for p in prices[:5]],
        ))

    return cards


@router.get("/qdrant-status")
async def get_qdrant_status():
    """Get Qdrant collection stats."""
    from app.services.qdrant_service import qdrant_service
    return qdrant_service.get_all_collections_info()
