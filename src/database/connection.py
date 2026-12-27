
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

from src.core.config import settings


# Create PostgreSQL database engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)


# Create database sessions
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# Database dependency for FastAPI
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


# Close database connection
async def close_db():
    await engine.dispose()


# Temporary database connection test
async def test_connection():
    async with engine.connect() as connection:
        result = await connection.execute(text("SELECT 1"))
        print("Database connection successful:", result.scalar())

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(test_connection())
