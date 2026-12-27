from datetime import datetime
from typing import Literal, Any

from pydantic import BaseModel, ConfigDict, Field


class ConnectorCreate(BaseModel):
    provider: Literal[
        "salesforce",
        "hubspot",
        "jira",
        "servicenow",
        "zendesk",
    ]

    name: str = Field(min_length=2, max_length=150)

    config: dict[str, Any] = Field(default_factory=dict)


class ConnectorResponse(BaseModel):
    id: int
    provider: str
    name: str
    status: str
    last_sync_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
