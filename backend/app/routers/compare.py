"""Compare endpoints — product comparison dropdown + trigger comparison."""

from dataclasses import asdict
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.compare_service import (
    get_dropdown_options, DURATION_OPTIONS,
    run_product_comparison, save_comparison_to_db,
)
from app.schemas.compare_schemas import CompareRunRequest

router = APIRouter(prefix="/api/compare", tags=["compare"])


@router.get("/products")
async def list_compare_products():
    """Products dropdown + duration options for the Compare UI."""
    return {
        "products": get_dropdown_options(),
        "durations": DURATION_OPTIONS,
    }


@router.post("/run")
async def run_comparison(
    req: CompareRunRequest,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a full comparison scrape + AI analysis."""
    if req.duration_months not in [3, 6, 9, 12]:
        raise HTTPException(status_code=400, detail="duration_months must be 3, 6, 9, or 12")

    try:
        result = await run_product_comparison(
            req.product_id, req.duration_months, req.city,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Persist to DB in background
    try:
        await save_comparison_to_db(result, db)
    except Exception as e:
        # Log but don't fail the response
        import logging
        logging.getLogger(__name__).error(f"DB save failed: {e}")

    return asdict(result)


@router.post("/checkout/run")
async def run_checkout(
    req: CompareRunRequest,
):
    """Checkout-verified comparison: login, add to cart, extract billing breakdown."""
    from app.services.checkout_service import run_checkout_comparison

    if req.duration_months not in [3, 6, 9, 12]:
        raise HTTPException(status_code=400, detail="duration_months must be 3, 6, 9, or 12")

    try:
        result = await run_checkout_comparison(
            req.product_id, req.duration_months, req.city,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return result


@router.post("/checkout/cart")
async def run_cart_checkout(
    req: dict,
):
    """Multi-product checkout comparison: build carts across competitors."""
    from app.services.checkout_service import run_cart_comparison

    items = req.get("items", [])
    city = req.get("city", "Delhi")

    if not items:
        raise HTTPException(status_code=400, detail="items list cannot be empty")

    try:
        result = await run_cart_comparison(items, city)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return result.to_dict()
