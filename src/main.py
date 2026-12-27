
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from src.core.config import settings
from src.database.connection import AsyncSessionLocal
from src.mongodb.connection import (
    connect_to_mongodb,
    close_mongodb_connection,
    get_database,
)

from src.api.tenant import router as tenant_router
from src.api.user import router as user_router
from src.api.auth import router as auth_router
from src.api.profile import router as profile_router
from src.api.admin import router as admin_router
from src.api.document import router as document_router
from src.api.document_list import router as document_list_router
from src.api.rag import router as rag_router
from src.api.connector import router as connector_router
from src.api.approval import router as approval_router
from src.api.agent import router as agent_router

from src.connectors.webhooks.receiver import router as webhook_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongodb()
    yield
    await close_mongodb_connection()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
)


app.include_router(tenant_router)
app.include_router(user_router)
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(admin_router)
app.include_router(document_router)
app.include_router(document_list_router)
app.include_router(rag_router)
app.include_router(connector_router)
app.include_router(approval_router)
app.include_router(agent_router)
app.include_router(webhook_router)


@app.get("/")
async def root():
    return {
        "message": "Enterprise AI Operations Platform is running!",
        "environment": settings.APP_ENV,
    }


@app.get("/health")
async def health():
    database_status = "healthy"
    mongodb_status = "healthy"

    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
    except Exception:
        database_status = "unhealthy"

    try:
        db = get_database()
        await db.command("ping")
    except Exception:
        mongodb_status = "unhealthy"

    overall_status = (
        "healthy"
        if database_status == "healthy"
        and mongodb_status == "healthy"
        else "unhealthy"
    )

    response = {
        "status": overall_status,
        "application": settings.APP_NAME,
        "dependencies": {
            "postgresql": database_status,
            "mongodb": mongodb_status,
        },
    }

    if overall_status == "unhealthy":
        raise HTTPException(
            status_code=503,
            detail=response,
        )

    return response
