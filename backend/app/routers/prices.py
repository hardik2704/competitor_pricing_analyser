"""Price data endpoints — surface prices, checkout snapshots, price changes."""

from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.surface_price import SurfacePrice
from app.models.checkout_snapshot import CheckoutSnapshot
from app.models.price_change import PriceChange
from app.schemas.schemas import (
    SurfacePriceResponse,
    CheckoutSnapshotResponse,
    PriceChangeResponse,
)

router = APIRouter(prefix="/api/prices", tags=["prices"])


# ── Surface Prices ──────────────────────────────────────────────────

@router.get("/surface", response_model=list[SurfacePriceResponse])
async def list_surface_prices(
    competitor_id: Optional[int] = None,
    product_name: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List surface (listed) prices with optional filters."""
    query = select(SurfacePrice).order_by(SurfacePrice.scraped_at.desc())

    if competitor_id:
        query = query.where(SurfacePrice.competitor_id == competitor_id)
    if product_name:
        query = query.where(SurfacePrice.product_name.ilike(f"%{product_name}%"))
    if category:
        query = query.where(SurfacePrice.category == category)

    query = query.limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/surface/latest", response_model=list[SurfacePriceResponse])
async def get_latest_surface_prices(
    competitor_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """Get the most recent surface price for each product-competitor combo."""
    # Subquery to find latest scraped_at per product+competitor
    subq = (
        select(
            SurfacePrice.competitor_id,
            SurfacePrice.product_name,
            func.max(SurfacePrice.scraped_at).label("max_scraped_at"),
        )
        .group_by(SurfacePrice.competitor_id, SurfacePrice.product_name)
        .subquery()
    )

    query = (
        select(SurfacePrice)
        .join(
            subq,
            and_(
                SurfacePrice.competitor_id == subq.c.competitor_id,
                SurfacePrice.product_name == subq.c.product_name,
                SurfacePrice.scraped_at == subq.c.max_scraped_at,
            ),
        )
    )

    if competitor_id:
        query = query.where(SurfacePrice.competitor_id == competitor_id)

    result = await db.execute(query)
    return result.scalars().all()


# ── Checkout Snapshots ──────────────────────────────────────────────

@router.get("/checkout", response_model=list[CheckoutSnapshotResponse])
async def list_checkout_snapshots(
    competitor_id: Optional[int] = None,
    product_name: Optional[str] = None,
    rental_duration: Optional[int] = None,
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List checkout-verified prices with optional filters."""
    query = select(CheckoutSnapshot).order_by(CheckoutSnapshot.extracted_at.desc())

    if competitor_id:
        query = query.where(CheckoutSnapshot.competitor_id == competitor_id)
    if product_name:
        query = query.where(CheckoutSnapshot.product_name.ilike(f"%{product_name}%"))
    if rental_duration:
        query = query.where(CheckoutSnapshot.rental_duration_months == rental_duration)

    query = query.limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


# ── Price Changes ───────────────────────────────────────────────────

@router.get("/changes", response_model=list[PriceChangeResponse])
async def list_price_changes(
    competitor_id: Optional[int] = None,
    change_type: Optional[str] = None,
    days: int = Query(default=7, le=90),
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List recent price changes."""
    cutoff = datetime.utcnow() - timedelta(days=days)
    query = (
        select(PriceChange)
        .where(PriceChange.detected_at >= cutoff)
        .order_by(PriceChange.detected_at.desc())
    )

    if competitor_id:
        query = query.where(PriceChange.competitor_id == competitor_id)
    if change_type:
        query = query.where(PriceChange.change_type == change_type)

    query = query.limit(limit)
    result = await db.execute(query)
    return result.scalars().all()
