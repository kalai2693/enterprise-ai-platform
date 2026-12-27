
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_current_user
from src.core.permissions import require_roles
from src.database.connection import get_db
from src.models.user import User
from src.models.role import UserRole
from src.models.connector_record import ConnectorRecord
from src.schemas.connector import ConnectorCreate, ConnectorResponse
from src.services.connector_service import (
    create_connector,
    get_connectors,
    get_connector_by_id,
)
from src.tasks.connector_tasks import sync_connector_task


router = APIRouter(
    prefix="/connectors",
    tags=["Connectors"],
)


@router.post(
    "/",
    response_model=ConnectorResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_connector(
    connector_data: ConnectorCreate,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER)
    ),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await create_connector(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id,
            connector_data=connector_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.get(
    "/",
    response_model=list[ConnectorResponse],
)
async def list_connectors(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_connectors(
        db=db,
        tenant_id=current_user.tenant_id,
    )


@router.post("/{connector_id}/sync")
async def start_connector_sync(
    connector_id: int,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER)
    ),
):
    task = sync_connector_task.delay(
        tenant_id=current_user.tenant_id,
        connector_id=connector_id,
    )

    return {
        "message": "Connector synchronization queued",
        "task_id": task.id,
        "connector_id": connector_id,
        "status": "queued",
    }


@router.get("/{connector_id}/records")
async def list_connector_records(
    connector_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    connector = await get_connector_by_id(
        db=db,
        tenant_id=current_user.tenant_id,
        connector_id=connector_id,
    )

    if connector is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connector not found",
        )

    result = await db.execute(
        select(ConnectorRecord)
        .where(
            ConnectorRecord.tenant_id == current_user.tenant_id,
            ConnectorRecord.connector_id == connector_id,
        )
        .order_by(ConnectorRecord.id)
    )

    records = result.scalars().all()

    return [
        {
            "id": record.id,
            "external_id": record.external_id,
            "payload": record.payload,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
        }
        for record in records
    ]
