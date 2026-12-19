# This module provides functions to interact with the Qdrant vector store for storing and managing document embeddings.
import uuid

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

from config import settings


COLLECTION_NAME = "kubeai_documents"
VECTOR_SIZE = 384


def get_qdrant_client():
    return QdrantClient(
        url=settings.QDRANT_URL,
        timeout=10,
    )


def ensure_collection():
    client = get_qdrant_client()

    collections = client.get_collections()

    collection_names = [
        collection.name
        for collection in collections.collections
    ]

    if COLLECTION_NAME not in collection_names:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )

    client.create_payload_index(
        collection_name=COLLECTION_NAME,
        field_name="document_id",
        field_schema=PayloadSchemaType.KEYWORD,
    )

    return COLLECTION_NAME


def store_document_chunks(
    document_id: str,
    filename: str,
    chunks: list[str],
    embeddings: list[list[float]],
    source_url: str | None = None,
):
    if len(chunks) != len(embeddings):
        raise ValueError("Chunk and embedding counts do not match.")

    client = get_qdrant_client()

    ensure_collection()

    points = []

    namespace = uuid.UUID(document_id)

    for index, (chunk, embedding) in enumerate(
        zip(chunks, embeddings)
    ):
        point_id = str(
            uuid.uuid5(namespace, str(index))
        )

        points.append(
            PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": index,
                    "text": chunk,
                    "source_url": source_url,
                },
            )
        )

    if points:
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True,
        )

    return len(points)


def delete_document_vectors(document_id: str):
    client = get_qdrant_client()

    collections = client.get_collections()

    if COLLECTION_NAME not in [
        collection.name
        for collection in collections.collections
    ]:
        return

    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="document_id",
                    match=MatchValue(value=document_id),
                )
            ]
        ),
        wait=True,
    )