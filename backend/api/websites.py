# This file defines the FastAPI router for website ingestion. It handles the process of fetching a webpage, extracting its content, 
# chunking the text, generating embeddings, and storing the data in both PostgreSQL and Qdrant. 
# The router provides an endpoint for ingesting websites and includes error handling to ensure that any failures during the process are logged 
# and managed appropriately.


import logging
import re
import uuid
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl

from database.documents import (
    create_document,
    complete_document,
    fail_document,
)

from services.website_scraper import fetch_webpage
from services.chunker import chunk_text
from services.embedding import generate_embeddings
from services.vector_store import (
    store_document_chunks,
    delete_document_vectors,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/websites",
    tags=["Website Ingestion"],
)


class WebsiteRequest(BaseModel):
    url: HttpUrl


def create_safe_filename(hostname: str, title: str) -> str:
    raw_name = f"website_{hostname}_{title[:80]}"

    # Keep only filename-safe characters.
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", raw_name)

    return f"{safe_name[:250]}.txt"


@router.post("/ingest")
def ingest_website(request: WebsiteRequest):

    document_id = str(uuid.uuid4())
    document_created = False
    vectors_stored = False

    try:
        # Step 1: Fetch and extract webpage content.
        webpage = fetch_webpage(str(request.url))

        source_url = webpage["url"]
        title = webpage["title"]

        hostname = urlparse(source_url).hostname or "website"

        filename = create_safe_filename(hostname, title)

        extracted_text = webpage["text"]

        # Step 2: Split extracted content into chunks.
        chunks = chunk_text(extracted_text)

        if not chunks:
            raise ValueError(
                "No usable text chunks were generated."
            )

        # Step 3: Create PostgreSQL document record.
        create_document(
            document_id=document_id,
            filename=filename,
            content_type="text/html",
            file_size=webpage["content_size"],
            source_url=source_url,
        )

        document_created = True

        # Step 4: Generate embeddings.
        embeddings = generate_embeddings(chunks)

        # Step 5: Store vectors in Qdrant.
        stored_count = store_document_chunks(
            document_id=document_id,
            filename=filename,
            chunks=chunks,
            embeddings=embeddings,
            source_url=source_url,
        )

        vectors_stored = stored_count > 0

        if stored_count != len(chunks):
            raise RuntimeError(
                "Not all webpage chunks were stored in Qdrant."
            )

        # Step 6: Mark PostgreSQL record completed.
        complete_document(
            document_id=document_id,
            chunk_count=len(chunks),
        )

        return {
            "status": "completed",
            "document_id": document_id,
            "title": title,
            "filename": filename,
            "source_url": source_url,
            "chunks": len(chunks),
        }

    except ValueError as exc:

        if document_created:
            try:
                if vectors_stored:
                    delete_document_vectors(document_id)

                fail_document(
                    document_id=document_id,
                    error_message=str(exc),
                )
            except Exception:
                pass

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        logger.exception(
            "Website ingestion failed for URL: %s",
            str(request.url),
        )

        try:
            if vectors_stored:
                delete_document_vectors(document_id)

            if document_created:
                fail_document(
                    document_id=document_id,
                    error_message="Internal website ingestion error.",
                )
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc
