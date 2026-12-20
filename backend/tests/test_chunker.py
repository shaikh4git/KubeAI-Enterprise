import pytest

from services.chunker import chunk_text


def test_chunk_text_splits_into_chunks():
    text = "one two three four five six"

    chunks = chunk_text(text, chunk_size=3, chunk_overlap=0)

    assert chunks == [
        "one two three",
        "four five six",
    ]


def test_chunk_text_preserves_overlap():
    text = "one two three four five six"

    chunks = chunk_text(text, chunk_size=3, chunk_overlap=1)

    assert chunks == [
        "one two three",
        "three four five",
        "five six",
    ]


def test_chunk_text_handles_empty_input():
    assert chunk_text("") == []


def test_chunk_text_rejects_zero_chunk_size():
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size=0)


def test_chunk_text_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size=3, chunk_overlap=3)


def test_chunk_text_rejects_negative_overlap():
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size=3, chunk_overlap=-1)
