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


class ConversationSummary(ConversationResponse):
    """A conversation in the patient's list, with what the list shows."""

    message_count: int = 0
    # Specialty of the last AI doctor who replied, if any.
    specialty: str | None = None
    # The latest message, shortened.
    preview: str | None = None

    class Config:
        from_attributes = True