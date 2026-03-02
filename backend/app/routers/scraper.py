"""Scraper control endpoints — trigger scrapes, check status."""

from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.competitor import Competitor
from app.services.scraper_service import scraper_service

router = APIRouter(prefix="/api/scraper", tags=["scraper"])


@router.post("/run")
async def trigger_scrape(
    competitor_id: int | None = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger a surface price scrape."""
    if competitor_id:
        result = await db.execute(
            select(Competitor).where(Competitor.id == competitor_id)
        )
        competitor = result.scalar_one_or_none()
        if not competitor:
            return {"error": "Competitor not found"}
        competitors = [competitor]
    else:
        result = await db.execute(
            select(Competitor).where(Competitor.active == True)
        )
        competitors = result.scalars().all()

    if not competitors:
        return {"message": "No active competitors to scrape"}

    # Run scraper in background
    background_tasks.add_task(
        scraper_service.scrape_all,
        [(c.id, c.name, c.url) for c in competitors],
    )

    return {
        "message": f"Scraping started for {len(competitors)} competitor(s)",
        "competitors": [c.name for c in competitors],
    }


@router.get("/status")
async def get_scraper_status():
    """Get current scraper status."""
    return scraper_service.get_status()
