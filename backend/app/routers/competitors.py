"""Competitor registration & management endpoints (F1)."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.competitor import Competitor
from app.schemas.schemas import CompetitorCreate, CompetitorUpdate, CompetitorResponse

router = APIRouter(prefix="/api/competitors", tags=["competitors"])


@router.post("/", response_model=CompetitorResponse)
async def create_competitor(data: CompetitorCreate, db: AsyncSession = Depends(get_db)):
    """Register a new competitor to track."""
    competitor = Competitor(**data.model_dump())
    db.add(competitor)
    await db.commit()
    await db.refresh(competitor)
    return competitor


@router.get("/", response_model=list[CompetitorResponse])
async def list_competitors(
    active_only: bool = True,
    db: AsyncSession = Depends(get_db),
):
    """List all registered competitors."""
    query = select(Competitor)
    if active_only:
        query = query.where(Competitor.active == True)
    query = query.order_by(Competitor.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{competitor_id}", response_model=CompetitorResponse)
async def get_competitor(competitor_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single competitor by ID."""
    result = await db.execute(select(Competitor).where(Competitor.id == competitor_id))
    competitor = result.scalar_one_or_none()
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")
    return competitor


@router.put("/{competitor_id}", response_model=CompetitorResponse)
async def update_competitor(
    competitor_id: int,
    data: CompetitorUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update competitor details."""
    result = await db.execute(select(Competitor).where(Competitor.id == competitor_id))
    competitor = result.scalar_one_or_none()
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(competitor, key, value)

    await db.commit()
    await db.refresh(competitor)
    return competitor


@router.delete("/{competitor_id}")
async def delete_competitor(competitor_id: int, db: AsyncSession = Depends(get_db)):
    """Deactivate a competitor (soft delete)."""
    result = await db.execute(select(Competitor).where(Competitor.id == competitor_id))
    competitor = result.scalar_one_or_none()
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    competitor.active = False
    await db.commit()
    return {"message": f"Competitor '{competitor.name}' deactivated"}
