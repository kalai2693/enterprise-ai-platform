
from datetime import datetime, timezone

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.connection import AsyncSessionLocal
from src.models.document import Document
from src.models.document_chunk import DocumentChunk
from src.services.document_processor import extract_text
from src.rag.chunker import split_text
from src.rag.embeddings import generate_embedding
from src.mongodb.connection import get_database


async def sync_document_to_mongodb(
    document: Document,
    chunk_count: int = 0,
):
    """
    Store or update document metadata in MongoDB.
    PostgreSQL remains the primary database.
    """
    try:
        db = get_database()
        collection = db["documents"]

        await collection.update_one(
            {
                "document_id": document.id,
                "tenant_id": document.tenant_id,
            },
            {
                "$set": {
                    "document_id": document.id,
                    "tenant_id": document.tenant_id,
                    "uploaded_by": document.uploaded_by,
                    "filename": document.filename,
                    "file_path": document.file_path,
                    "content_type": document.content_type,
                    "status": document.status,
                    "chunk_count": chunk_count,
                    "updated_at": datetime.now(timezone.utc),
                },
                "$setOnInsert": {
                    "created_at": document.created_at,
                },
            },
            upsert=True,
        )

        print(
            f"Document {document.id} metadata synced to MongoDB."
        )

    except Exception as error:
        print(
            f"MongoDB metadata sync failed for "
            f"document {document.id}: {error}"
        )


async def create_document(
    db: AsyncSession,
    tenant_id: int,
    uploaded_by: int,
    filename: str,
    file_path: str,
    content_type: str,
) -> Document:

    document = Document(
        tenant_id=tenant_id,
        uploaded_by=uploaded_by,
        filename=filename,
        file_path=file_path,
        content_type=content_type,
        status="uploaded",
    )

    db.add(document)
    await db.commit()
    await db.refresh(document)

    await sync_document_to_mongodb(document)

    return document


async def process_document(
    document_id: int,
    tenant_id: int,
):
    async with AsyncSessionLocal() as db:

        result = await db.execute(
            select(Document).where(
                Document.id == document_id,
                Document.tenant_id == tenant_id,
            )
        )

        document = result.scalar_one_or_none()

        if document is None:
            return {
                "status": "not_found",
                "document_id": document_id,
            }

        try:
            document.status = "processing"
            await db.commit()

            await sync_document_to_mongodb(document)

            extracted_text = extract_text(document.file_path)

            chunks = split_text(extracted_text)

            await db.execute(
                delete(DocumentChunk).where(
                    DocumentChunk.document_id == document.id,
                    DocumentChunk.tenant_id == tenant_id,
                )
            )

            document.extracted_text = extracted_text

            for index, chunk_content in enumerate(chunks):

                embedding = generate_embedding(chunk_content)

                chunk = DocumentChunk(
                    document_id=document.id,
                    tenant_id=tenant_id,
                    chunk_index=index,
                    content=chunk_content,
                    embedding=embedding,
                )

                db.add(chunk)

            document.status = "processed"
            await db.commit()

            await sync_document_to_mongodb(
                document,
                chunk_count=len(chunks),
            )

            print(
                f"Document {document_id} processed successfully. "
                f"Total chunks: {len(chunks)}"
            )

            return {
                "status": "processed",
                "document_id": document_id,
                "chunk_count": len(chunks),
            }

        except Exception as error:
            await db.rollback()

            result = await db.execute(
                select(Document).where(
                    Document.id == document_id,
                    Document.tenant_id == tenant_id,
                )
            )

            document = result.scalar_one_or_none()

            if document:
                document.status = "failed"
                await db.commit()
                await sync_document_to_mongodb(document)

            print(f"Document processing failed: {error}")

            raise
