from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ApprovalRequestCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5, max_length=5000)


class ApprovalDecision(BaseModel):
    status: Literal["approved", "rejected"]
    decision_comment: str | None = Field(
        default=None,
        max_length=2000,
    )


class ApprovalResponse(BaseModel):
    id: int
    tenant_id: int
    requested_by: int
    title: str
    description: str
    status: str
    reviewed_by: int | None
    decision_comment: str | None
    created_at: datetime
    reviewed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)