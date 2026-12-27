from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Enum as SQLEnum

from backend.app.db.database import Base


class MessageRole(str, Enum):
    USER = "user"
    AGENT = "agent"


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey(
            "conversations.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    # The migration made this a VARCHAR(20) holding "USER"/"AGENT", not a
    # Postgres enum type; say so, or SQLAlchemy casts to a "messagerole" type
    # that does not exist whenever it inserts several messages at once.
    role: Mapped[MessageRole] = mapped_column(
        SQLEnum(MessageRole, native_enum=False, length=20),
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # For agent replies: the specialty of the AI doctor who answered
    # (e.g. "cardiology"). Null for patient messages and older replies.
    specialty: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    conversation = relationship(
        "Conversation",
        back_populates="messages",
    )