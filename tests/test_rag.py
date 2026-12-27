
from src.rag.chunker import split_text


def test_split_text_returns_chunks():
    text = "Oracle DBA manages databases."

    chunks = split_text(text)

    assert len(chunks) == 1
    assert chunks[0] == text


def test_split_text_empty_input():
    chunks = split_text("")

    assert chunks == []


def test_split_text_respects_chunk_size():
    text = "A" * 1200

    chunks = split_text(
        text,
        chunk_size=500,
        overlap=50,
    )

    assert len(chunks) == 3
    assert all(len(chunk) <= 500 for chunk in chunks)


def test_split_text_preserves_content_with_overlap():
    text = "A" * 1000

    chunks = split_text(
        text,
        chunk_size=500,
        overlap=50,
    )

    assert chunks[0][-50:] == chunks[1][:50]
