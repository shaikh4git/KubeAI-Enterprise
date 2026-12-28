# This file is part of the backend services for document processing.
# It provides functionality to extract text from various document formats, including PDF, DOCX, and TXT files.
# The extract_text function reads the content of a file based on its extension and returns the extracted text.


# BytesIO is used to create an in-memory binary stream, which allows the code to read file content from bytes rather than from a physical file 
# on disk.This is particularly useful for processing uploaded files or files fetched from external sources without needing to save them locally.

from io import BytesIO 
from pathlib import Path 
from docx import Document 
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def extract_text(filename: str, file_content: bytes) -> str:
    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {extension}"
        )

    if extension == ".pdf":
        reader = PdfReader(BytesIO(file_content))

        pages = [
            page.extract_text() or ""
            for page in reader.pages
        ]

        text = "\n".join(pages)
    elif extension in {".txt", ".md"}:
        text = file_content.decode("utf-8-sig")

    elif extension == ".docx":
        document = Document(BytesIO(file_content))

        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    else:
        text = file_content.decode("utf-8-sig")

    text = text.strip()

    if not text:
        raise ValueError("Document contains no extractable text.")

    return text
