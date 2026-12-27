from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.common import UTCDateTime
from backend.app.db.models.messages import MessageRole


class UserMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    # Specialty of the doctor the patient picked (e.g. "cardiology"), if any.
    # The agents use it when the message does not point to another specialty.
    specialty: str | None = Field(default=None, max_length=50)


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: MessageRole
    content: str
    specialty: str | None = None
    created_at: UTCDateTime

    model_config = ConfigDict(
        from_attributes=True
    )