from datetime import datetime

from backend.app.schemas.common import UTCDateTime
from pydantic import BaseModel


class ConversationCreate(BaseModel):
    title: str | None = None


class ConversationResponse(BaseModel):
    id: int
    title: str | None
    created_at: UTCDateTime
    updated_at: UTCDateTime

    class Config:
        from_attributes = True