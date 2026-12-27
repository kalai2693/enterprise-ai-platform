
import httpx

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_current_user
from src.database.connection import get_db
from src.models.user import User
from src.rag.retriever import search_similar_chunks
from src.rag.generator import generate_answer
from src.agents.guardrails import (
    validate_user_question,
    GuardrailViolation,
)


router = APIRouter(
    prefix="/agents",
    tags=["AI Agents"],
)


class AgentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=5, ge=1, le=20)


@router.post("/ask")
async def ask_knowledge_agent(
    request: AgentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        question = validate_user_question(request.question)
    except GuardrailViolation as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    results = await search_similar_chunks(
        db=db,
        tenant_id=current_user.tenant_id,
        question=question,
        limit=request.limit,
    )

    if not results:
        return {
            "agent": "enterprise_knowledge_agent",
            "status": "completed",
            "answer": "No relevant information was found in your uploaded documents.",
            "sources": [],
            "total_results": 0,
        }

    context = "\n\n".join(
        result["content"] for result in results
    )

    try:
        answer = await generate_answer(
            question=question,
            context=context,
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="AI service is currently unavailable.",
        )

    return {
        "agent": "enterprise_knowledge_agent",
        "status": "completed",
        "answer": answer,
        "sources": results,
        "total_results": len(results),
    }
