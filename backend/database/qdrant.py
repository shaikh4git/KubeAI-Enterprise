# This file is part of the backend services for interacting with the Qdrant vector database.
from qdrant_client import QdrantClient

from config import settings


def check_qdrant() -> dict:
    client = QdrantClient(
        url=settings.QDRANT_URL,
        timeout=3,
    )

    collections = client.get_collections()

    return {
        "status": "connected",
        "database": "qdrant",
        "collections": [
            collection.name
            for collection in collections.collections
        ],
    }