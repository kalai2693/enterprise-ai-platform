
import asyncio

from src.mongodb.connection import (
    connect_to_mongodb,
    get_database,
    close_mongodb_connection,
)


async def main():
    try:
        await connect_to_mongodb()

        db = get_database()

        collections = await db.list_collection_names()

        print("MongoDB test successful!")
        print("Database:", db.name)
        print("Collections:", collections)

    finally:
        await close_mongodb_connection()


if __name__ == "__main__":
    asyncio.run(main())
