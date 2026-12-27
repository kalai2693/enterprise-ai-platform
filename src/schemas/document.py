
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    id: int
    tenant_id: int
    uploaded_by: int
    filename: str
    content_type: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
