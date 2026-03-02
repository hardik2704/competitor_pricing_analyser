"""PriceWatch AI v2.0 — FastAPI Application Entry Point"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db

# Import all models so SQLAlchemy registers them
from app.models.competitor import Competitor  # noqa: F401
from app.models.surface_price import SurfacePrice  # noqa: F401
from app.models.checkout_snapshot import CheckoutSnapshot  # noqa: F401
from app.models.price_change import PriceChange  # noqa: F401
from app.models.alert import Alert  # noqa: F401
from app.models.my_product import MyProduct  # noqa: F401
from app.models.ai_analysis import AIAnalysis  # noqa: F401
from app.models.pc_product import PCProduct  # noqa: F401
from app.models.pc_comparison import PCPriceResult, PCComparisonSnapshot, PCSnapshotResult  # noqa: F401

# Import routers
from app.routers import competitors, prices, dashboard, scraper, compare


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # ── Startup ─────────────────────────────────────────────
    print("🚀 PriceWatch AI v2.0 starting up...")

    # Initialize database tables
    await init_db()
    print("✅ Database tables created")

    # Initialize Qdrant collections
    from app.services.qdrant_service import qdrant_service
    await qdrant_service.initialize()
    print("✅ Qdrant collections initialized")

    # Seed default competitors
    from app.seed import seed_competitors, seed_pc_products
    await seed_competitors()
    await seed_pc_products()

    print("🟢 PriceWatch AI v2.0 ready!")
    print(f"   Environment: {settings.app_env}")
    print(f"   Database: {settings.database_url.split('///')[-1] if 'sqlite' in settings.database_url else 'PostgreSQL'}")
    print(f"   Qdrant: {'Cloud' if settings.qdrant_url else 'In-Memory'}")

    yield

    # ── Shutdown ────────────────────────────────────────────
    print("👋 PriceWatch AI shutting down...")


# ── Create App ──────────────────────────────────────────────────

app = FastAPI(
    title="PriceWatch AI v2.0",
    description="Checkout-Verified Competitive Pricing Intelligence for RentBasket.com",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(competitors.router)
app.include_router(prices.router)
app.include_router(dashboard.router)
app.include_router(scraper.router)
app.include_router(compare.router)


@app.get("/")
async def root():
    return {
        "name": "PriceWatch AI",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
