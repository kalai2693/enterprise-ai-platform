
import re

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.document_chunk import DocumentChunk
from src.rag.embeddings import generate_embedding


async def search_similar_chunks(
    db: AsyncSession,
    tenant_id: int,
    question: str,
    limit: int = 5,
):
    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    if limit < 1:
        raise ValueError("Limit must be greater than zero")

    query_embedding = generate_embedding(question)

    # 1. Vector search
    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    )

    vector_statement = (
        select(DocumentChunk, distance.label("distance"))
        .where(
            DocumentChunk.tenant_id == tenant_id,
            DocumentChunk.embedding.is_not(None),
        )
        .order_by(distance)
        .limit(limit)
    )

    vector_result = await db.execute(vector_statement)
    vector_rows = vector_result.all()

    # 2. PostgreSQL full-text keyword search
    stop_words = {
        "what", "are", "the", "of", "an",
        "a", "is", "to", "in", "for", "and",
    }

    keywords = re.findall(r"[a-zA-Z0-9]+", question.lower())

    search_terms = [
        word for word in keywords
        if word not in stop_words
    ]

    keyword_rows = []

    if search_terms:
        tsquery_text = " | ".join(search_terms)

        search_query = func.to_tsquery(
            "english",
            tsquery_text,
        )

        search_vector = func.to_tsvector(
            "english",
            DocumentChunk.content,
        )

        keyword_statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.tenant_id == tenant_id,
                search_vector.op("@@")(search_query),
            )
            .limit(limit)
        )

        keyword_result = await db.execute(keyword_statement)
        keyword_rows = keyword_result.scalars().all()

    # 3. Combine results and remove duplicate content
    combined = {}
    seen_content = {}

    for chunk, distance_value in vector_rows:
        content_key = " ".join(chunk.content.lower().split())

        if content_key in seen_content:
            continue

        seen_content[content_key] = chunk.id

        combined[chunk.id] = {
            "document_id": chunk.document_id,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "distance": float(distance_value),
            "search_type": "vector",
        }

    for chunk in keyword_rows:
        content_key = " ".join(chunk.content.lower().split())

        if content_key in seen_content:
            existing_id = seen_content[content_key]
            combined[existing_id]["search_type"] = "hybrid"
            continue

        seen_content[content_key] = chunk.id

        combined[chunk.id] = {
            "document_id": chunk.document_id,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "distance": None,
            "search_type": "keyword",
        }

    return list(combined.values())[:limit]
