
# This module retrieves relevant document chunks from Qdrant
# using semantic similarity search.

from services.embedding import generate_embeddings
from services.vector_store import (
    get_qdrant_client,
    COLLECTION_NAME,
)


def retrieve_relevant_chunks(
    question: str,
    top_k: int = 5,
    score_threshold: float | None = None,
) -> list[dict]:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    # Step 1: Convert the user's question into an embedding.
    question_embedding = generate_embeddings(
        [question.strip()]
    )[0]

    # Step 2: Connect to Qdrant.
    client = get_qdrant_client()

    # Step 3: Search for the most relevant document chunks.
    search_response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=question_embedding,
        limit=top_k,
        with_payload=True,
        score_threshold=score_threshold,
    )

    # Step 4: Format the retrieved results.
    results = []

    for point in search_response.points:

        payload = point.payload or {}

        results.append({
            "document_id": payload.get("document_id"),
            "filename": payload.get("filename"),
            "chunk_index": payload.get("chunk_index"),
            "text": payload.get("text"),
            "score": point.score,
            "source_url": payload.get("source_url"),
        })

    return results
