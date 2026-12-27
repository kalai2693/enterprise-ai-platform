
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_current_user
from src.core.permissions import require_roles
from src.database.connection import get_db
from src.models.user import User
from src.models.role import UserRole

from src.schemas.approval import (
    ApprovalRequestCreate,
    ApprovalDecision,
    ApprovalResponse,
)

from src.services.approval_service import (
    create_approval_request,
    get_approval_requests,
    decide_approval_request,
)

router = APIRouter(
    prefix="/approvals",
    tags=["Approvals"],
)


@router.post(
    "/",
    response_model=ApprovalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_approval(
    request_data: ApprovalRequestCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_approval_request(
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        request_data=request_data,
    )


@router.get(
    "/mine",
    response_model=list[ApprovalResponse],
)
async def list_my_approvals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_approval_requests(
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
    )


@router.get(
    "/",
    response_model=list[ApprovalResponse],
)
async def list_tenant_approvals(
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER)
    ),
    db: AsyncSession = Depends(get_db),
):
    return await get_approval_requests(
        db=db,
        tenant_id=current_user.tenant_id,
    )


@router.patch(
    "/{approval_id}/decision",
    response_model=ApprovalResponse,
)
async def review_approval(
    approval_id: int,
    decision: ApprovalDecision,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.MANAGER)
    ),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await decide_approval_request(
            db=db,
            tenant_id=current_user.tenant_id,
            approval_id=approval_id,
            reviewer=current_user,
            decision=decision,
        )
    except ValueError as exc:
        message = str(exc)

        error_status = (
            status.HTTP_404_NOT_FOUND
            if message == "Approval request not found"
            else status.HTTP_409_CONFLICT
        )

        raise HTTPException(
            status_code=error_status,
            detail=message,
        )
