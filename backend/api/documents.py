
# This module defines the API endpoints for managing documents, including uploading, retrieving, and deleting documents.
# It handles file validation, text extraction, chunking, embedding generation, and interaction with the vector store.
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from database.documents import (
    create_document,
    complete_document,
    fail_document,
    list_documents,
    get_document,
    delete_document_record,
)

from services.document_processor import extract_text
from services.chunker import chunk_text
from services.embedding import generate_embeddings
from services.vector_store import (
    store_document_chunks,
    delete_document_vectors,
)

router = APIRouter(prefix="/api/documents", tags=["Documents"])

MAX_FILE_SIZE = 20 * 1024 * 1024

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()

    if not filename or extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX, TXT and MD files are supported.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 20 MB.",
        )

    document_id = str(uuid.uuid4())

    create_document(
        document_id=document_id,
        filename=filename,
        content_type=file.content_type,
        file_size=len(content),
    )

    try:
        extracted_text = extract_text(filename, content)

        chunks = chunk_text(extracted_text)

        embeddings = generate_embeddings(chunks)

        store_document_chunks(
            document_id=document_id,
            filename=filename,
            chunks=chunks,
            embeddings=embeddings,
        )

        complete_document(
            document_id=document_id,
            chunk_count=len(chunks),
        )

        return {
            "status": "completed",
            "document_id": document_id,
            "filename": filename,
            "chunks": len(chunks),
        }

    except Exception as exc:

        try:
            delete_document_vectors(document_id)
        except Exception:
            pass

        try:
            fail_document(
                document_id=document_id,
                error_message=str(exc),
            )
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail="Document processing failed.",
        ) from exc


@router.get("/")
def get_documents():
    return {
        "documents": list_documents()
    }


@router.get("/{document_id}")
def get_document_details(document_id: str):

    try:
        uuid.UUID(document_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID.",
        )

    document = get_document(document_id)

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return document


@router.delete("/{document_id}")
def remove_document(document_id: str):

    try:
        uuid.UUID(document_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID.",
        )

    document = get_document(document_id)

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    delete_document_vectors(document_id)

    delete_document_record(document_id)

    return {
        "status": "deleted",
        "document_id": document_id,
        "filename": document["filename"],
    }
