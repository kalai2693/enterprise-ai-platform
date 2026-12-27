
from pymongo import AsyncMongoClient
from src.core.config import settings

client = None
database = None


async def connect_to_mongodb():
    global client, database

    mongo_url = settings.MONGODB_URL

    client = AsyncMongoClient(mongo_url)
    database = client["enterprise_ai_platform"]

    try:
        await client.admin.command("ping")
        print("MongoDB connected successfully")
    except Exception:
        await client.close()
        client = None
        database = None
        raise


async def close_mongodb_connection():
    global client, database

    if client is not None:
        await client.close()
        client = None
        database = None
        print("MongoDB connection closed")


def get_database():
    if database is None:
        raise RuntimeError("MongoDB is not connected")

    return database
    