import datetime
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.core.security import get_current_user
from backend.app.db.database import get_db
from backend.app.db.models.conversations import Conversation
from backend.app.db.models.messages import Message, MessageRole
from backend.app.db.models.users import User
from backend.app.schemas.messages import UserMessageCreate, MessageResponse

from langchain_core.messages import HumanMessage, AIMessage

from agents.app.graph.builder import app

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/conversations",
    tags=["Messages"],
)

@router.post(
    "/{conversation_id}/messages",
    status_code=status.HTTP_201_CREATED,
)
def create_user_message(
    conversation_id: int,
    message_data: UserMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    # Save user message
    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=message_data.content,
    )

    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    # Load previous conversation messages
    db_messages = (
        db.query(Message)
        .filter(
            Message.conversation_id == conversation.id
        )
        .order_by(Message.created_at.asc())
        .all()
    )

    # Convert DB messages to LangChain messages
    langchain_messages = []

    for message in db_messages:
        if message.role == MessageRole.USER:
            langchain_messages.append(
                HumanMessage(content=message.content)
            )

        elif message.role == MessageRole.AGENT:
            langchain_messages.append(
                AIMessage(content=message.content)
            )

    # Create state for FindCare graph
    state = {
        "messages": langchain_messages,
        "symptoms": [],
        "new_symptoms": [],
        "duration": None,
        "severity": None,
        "associated_symptoms": [],
        "red_flags": [],
        "is_emergency": False,
        "specialty": None,
        "preferred_specialty": message_data.specialty,
        "active_agent": None,
        "final_response": None,
    }

    # Call FindCare agent. If it fails (LLM rate limit, network, bad output),
    # drop the patient's message too, so the transcript never holds a question
    # without an answer and the patient can simply send it again.
    try:
        result = app.invoke(state)
        agent_response = (result.get("final_response") or "").strip()
        if not agent_response:
            raise RuntimeError("Agent returned an empty response")
    except Exception:
        logger.exception("Agent failed for conversation %s", conversation.id)
        db.delete(user_message)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The doctor could not reply right now. Please try again.",
        )

    # Save agent response
    agent_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.AGENT,
        content=agent_response,
        specialty=(
            "emergency_medicine"
            if result.get("is_emergency")
            else result.get("specialty")
        ),
    )

    db.add(agent_message)

    conversation.updated_at = datetime.datetime.utcnow()

    db.commit()
    db.refresh(agent_message)

    return {
        "user_message": MessageResponse.model_validate(user_message),
        "agent_message": MessageResponse.model_validate(agent_message),
    }
@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageResponse],
    status_code=status.HTTP_200_OK,
)
def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .all()
    )

    return messages    