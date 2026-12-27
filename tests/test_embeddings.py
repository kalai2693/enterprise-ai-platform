
import pytest

from src.rag.embeddings import generate_embedding


def test_embedding_has_384_dimensions():
    embedding = generate_embedding(
        "Oracle database administrator"
    )

    assert len(embedding) == 384


def test_embedding_values_are_valid():
    embedding = generate_embedding(
        "Monitor Oracle database performance"
    )

    assert all(isinstance(value, float) for value in embedding)


def test_embedding_rejects_empty_text():
    with pytest.raises(ValueError):
        generate_embedding("")
