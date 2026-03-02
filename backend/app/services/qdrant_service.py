"""Qdrant vector database service — collection management and search."""

from typing import Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    PayloadSchemaType,
)

from app.config import settings


class QdrantService:
    """Wrapper around Qdrant client for PriceWatch collections."""

    COLLECTIONS = {
        "checkout_prices": {
            "size": 1536,
            "distance": Distance.COSINE,
            "description": "Checkout-verified price records with full cost breakdown",
        },
        "product_catalog": {
            "size": 1536,
            "distance": Distance.COSINE,
            "description": "All known products across all competitors",
        },
        "ai_analyses": {
            "size": 1536,
            "distance": Distance.COSINE,
            "description": "Embedded AI analysis outputs for RAG retrieval",
        },
        "price_history": {
            "size": 768,
            "distance": Distance.COSINE,
            "description": "Historical surface price records for trend detection",
        },
    }

    def __init__(self):
        if settings.qdrant_url:
            self.client = QdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key,
            )
        else:
            # In-memory mode — no Docker needed
            self.client = QdrantClient(":memory:")
        self._initialized = False

    async def initialize(self):
        """Create all collections if they don't exist."""
        if self._initialized:
            return

        existing = [c.name for c in self.client.get_collections().collections]

        for name, config in self.COLLECTIONS.items():
            if name not in existing:
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(
                        size=config["size"],
                        distance=config["distance"],
                    ),
                )
                # Create payload indices for filtered search
                self._create_indices(name)
                print(f"✅ Created Qdrant collection: {name} ({config['description']})")
            else:
                print(f"ℹ️  Qdrant collection already exists: {name}")

        self._initialized = True

    def _create_indices(self, collection_name: str):
        """Create payload field indices for fast filtering."""
        index_fields = {
            "checkout_prices": [
                ("competitor_id", PayloadSchemaType.INTEGER),
                ("product_name", PayloadSchemaType.KEYWORD),
                ("rental_duration_months", PayloadSchemaType.INTEGER),
                ("is_checkout_verified", PayloadSchemaType.BOOL),
            ],
            "product_catalog": [
                ("competitor_id", PayloadSchemaType.INTEGER),
                ("category", PayloadSchemaType.KEYWORD),
                ("status", PayloadSchemaType.KEYWORD),
            ],
            "ai_analyses": [
                ("analysis_date", PayloadSchemaType.KEYWORD),
                ("immediate_action", PayloadSchemaType.KEYWORD),
            ],
            "price_history": [
                ("competitor_id", PayloadSchemaType.INTEGER),
                ("product_name", PayloadSchemaType.KEYWORD),
                ("rental_duration_months", PayloadSchemaType.INTEGER),
            ],
        }

        for field_name, field_type in index_fields.get(collection_name, []):
            try:
                self.client.create_payload_index(
                    collection_name=collection_name,
                    field_name=field_name,
                    field_schema=field_type,
                )
            except Exception:
                pass  # Index may already exist

    def upsert_point(
        self,
        collection_name: str,
        point_id: str,
        vector: list[float],
        payload: dict,
    ):
        """Insert or update a single vector point."""
        self.client.upsert(
            collection_name=collection_name,
            points=[
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            ],
        )

    def search(
        self,
        collection_name: str,
        query_vector: list[float],
        filter_conditions: Optional[dict] = None,
        limit: int = 10,
    ):
        """Search for similar vectors with optional metadata filters."""
        query_filter = None
        if filter_conditions:
            must_conditions = []
            for key, value in filter_conditions.items():
                must_conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )
            query_filter = Filter(must=must_conditions)

        return self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=limit,
        )

    def get_collection_info(self, collection_name: str):
        """Get collection stats."""
        return self.client.get_collection(collection_name)

    def get_all_collections_info(self) -> dict:
        """Get info for all PriceWatch collections."""
        result = {}
        for name in self.COLLECTIONS:
            try:
                info = self.client.get_collection(name)
                result[name] = {
                    "vectors_count": info.vectors_count,
                    "points_count": info.points_count,
                    "status": info.status.value if info.status else "unknown",
                }
            except Exception:
                result[name] = {"status": "not_found"}
        return result


# Singleton instance
qdrant_service = QdrantService()
