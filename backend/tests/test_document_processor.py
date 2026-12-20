from io import BytesIO

import pytest
from docx import Document

from services.document_processor import extract_text


def test_extract_text_from_txt():
    content = b"KubeAI Enterprise document processing"

    result = extract_text("sample.txt", content)

    assert result == "KubeAI Enterprise document processing"


def test_extract_text_from_markdown():
    content = b"# KubeAI Enterprise\n\nRAG application."

    result = extract_text("README.md", content)

    assert result == "# KubeAI Enterprise\n\nRAG application."


def test_extract_text_handles_utf8_bom():
    content = "\ufeffKubeAI Enterprise".encode("utf-8")

    result = extract_text("sample.txt", content)

    assert result == "KubeAI Enterprise"


def test_extract_text_from_docx():
    document = Document()
    document.add_paragraph("KubeAI Enterprise")
    document.add_paragraph("Automated testing")

    buffer = BytesIO()
    document.save(buffer)

    result = extract_text("sample.docx", buffer.getvalue())

    assert result == "KubeAI Enterprise\nAutomated testing"


def test_extract_text_rejects_unsupported_extension():
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_text("sample.exe", b"some content")


def test_extract_text_rejects_empty_document():
    with pytest.raises(ValueError, match="no extractable text"):
        extract_text("empty.txt", b"   ")
