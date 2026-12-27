
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from src.core.dependencies import get_current_user
from src.database.connection import get_db
from src.models.user import User
from src.rag.retriever import search_similar_chunks
from src.rag.generator import generate_answer


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


class RAGSearchRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=5, ge=1, le=20)


@router.post("/search")
async def rag_search(
    request: RAGSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = await search_similar_chunks(
        db=db,
        tenant_id=current_user.tenant_id,
        question=request.question,
        limit=request.limit,
    )

    return {
        "question": request.question,
        "total_results": len(results),
        "results": results,
    }


@router.post("/query")
async def rag_query(
    request: RAGSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = await search_similar_chunks(
        db=db,
        tenant_id=current_user.tenant_id,
        question=request.question,
        limit=request.limit,
    )

    if not results:
        return {
            "question": request.question,
            "answer": "No relevant information was found in the uploaded documents.",
            "total_results": 0,
            "sources": [],
        }

    context = "\n\n".join(
        result["content"] for result in results
    )

    try:
        answer = await generate_answer(
            question=request.question,
            context=context,
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to the Ollama AI service.",
        )

    return {
        "question": request.question,
        "answer": answer,
        "total_results": len(results),
        "sources": results,
    }
