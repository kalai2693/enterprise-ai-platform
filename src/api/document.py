
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.dependencies import get_current_user
from src.database.connection import get_db
from src.models.user import User
from src.schemas.document import DocumentResponse
from src.services.document_service import create_document
from src.tasks.document_tasks import process_document_task


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, TXT, and DOCX files are allowed",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Maximum file size is 10 MB",
        )

    upload_directory = (
        Path(settings.UPLOAD_DIR)
        / str(current_user.tenant_id)
    )

    upload_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    stored_filename = f"{uuid4().hex}{extension}"
    file_path = upload_directory / stored_filename

    try:
        file_path.write_bytes(content)

        document = await create_document(
            db=db,
            tenant_id=current_user.tenant_id,
            uploaded_by=current_user.id,
            filename=file.filename or stored_filename,
            file_path=str(file_path),
            content_type=(
                file.content_type
                or "application/octet-stream"
            ),
        )

    except Exception:
        file_path.unlink(missing_ok=True)
        raise

    finally:
        await file.close()

    try:
        process_document_task.delay(
            document.id,
            current_user.tenant_id,
        )

    except Exception as exc:
        # Keep the file and database record intact.
        # The document can be retried later.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Document was uploaded, but background "
                "processing could not be queued."
            ),
        ) from exc

    return document
