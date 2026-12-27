
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.approval import ApprovalRequest
from src.models.user import User
from src.schemas.approval import ApprovalRequestCreate, ApprovalDecision


async def create_approval_request(
    db: AsyncSession,
    tenant_id: int,
    user_id: int,
    request_data: ApprovalRequestCreate,
) -> ApprovalRequest:
    approval = ApprovalRequest(
        tenant_id=tenant_id,
        requested_by=user_id,
        title=request_data.title,
        description=request_data.description,
        status="pending",
    )

    db.add(approval)
    await db.commit()
    await db.refresh(approval)

    return approval


async def get_approval_requests(
    db: AsyncSession,
    tenant_id: int,
    user_id: int | None = None,
) -> list[ApprovalRequest]:
    query = select(ApprovalRequest).where(
        ApprovalRequest.tenant_id == tenant_id
    )

    if user_id is not None:
        query = query.where(
            ApprovalRequest.requested_by == user_id
        )

    query = query.order_by(ApprovalRequest.created_at.desc())

    result = await db.execute(query)
    return list(result.scalars().all())


async def get_approval_request(
    db: AsyncSession,
    tenant_id: int,
    approval_id: int,
) -> ApprovalRequest | None:
    result = await db.execute(
        select(ApprovalRequest).where(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.tenant_id == tenant_id,
        )
    )

    return result.scalar_one_or_none()


async def decide_approval_request(
    db: AsyncSession,
    tenant_id: int,
    approval_id: int,
    reviewer: User,
    decision: ApprovalDecision,
) -> ApprovalRequest:
    result = await db.execute(
        select(ApprovalRequest)
        .where(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.tenant_id == tenant_id,
        )
        .with_for_update()
    )

    approval = result.scalar_one_or_none()

    if approval is None:
        raise ValueError("Approval request not found")

    if approval.status != "pending":
        raise ValueError("This request has already been reviewed")

    if approval.requested_by == reviewer.id:
        raise ValueError("You cannot approve or reject your own request")

    approval.status = decision.status
    approval.reviewed_by = reviewer.id
    approval.decision_comment = decision.decision_comment
    approval.reviewed_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(approval)

    return approval
