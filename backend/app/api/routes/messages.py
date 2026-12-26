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

# Graph state kept on the conversation between turns.
CLINICAL_STATE_KEYS = (
    "symptoms",
    "duration",
    "severity",
    "associated_symptoms",
    "red_flags",
)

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
        .order_by(Message.created_at.asc(), Message.id.asc())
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

    # The doctor in charge: whoever answered last (the GP until she refers
    # the patient to a specialist), so a specialist keeps the conversation.
    current_specialty = next(
        (
            m.specialty
            for m in reversed(db_messages)
            if m.role == MessageRole.AGENT and m.specialty
        ),
        None,
    )

    # What earlier turns learnt; the doctors only reread the latest messages.
    known = conversation.clinical_state or {}

    # Create state for FindCare graph
    state = {
        "messages": langchain_messages,
        "symptoms": list(known.get("symptoms") or []),
        "new_symptoms": [],
        "duration": known.get("duration"),
        "severity": known.get("severity"),
        "associated_symptoms": list(known.get("associated_symptoms") or []),
        "red_flags": list(known.get("red_flags") or []),
        "is_emergency": False,
        "specialty": None,
        "preferred_specialty": message_data.specialty,
        "current_specialty": current_specialty,
        "responder": None,
        "handoff": None,
        "active_agent": None,
        "final_response": None,
    }

    # Call FindCare agent and save its replies. If either fails (LLM rate
    # limit, network, bad output, database), drop the patient's message too,
    # so the transcript never holds a question without an answer and the
    # patient can simply send it again.
    try:
        result = app.invoke(state)
        agent_response = (result.get("final_response") or "").strip()
        if not agent_response:
            raise RuntimeError("Agent returned an empty response")

        # On a referral turn the GP's handover comes first, then the
        # specialist's first answer; otherwise the one doctor's reply.
        responder = result.get("responder") or "general"
        replies = []
        if result.get("handoff"):
            replies.append(("general", result["handoff"]))
        replies.append((responder, agent_response))

        now = datetime.datetime.utcnow()
        agent_messages = []
        for offset, (specialty, content) in enumerate(replies):
            agent_message = Message(
                conversation_id=conversation.id,
                role=MessageRole.AGENT,
                content=content,
                specialty=specialty,
                created_at=now + datetime.timedelta(milliseconds=offset),
            )
            db.add(agent_message)
            agent_messages.append(agent_message)

        conversation.updated_at = now
        conversation.clinical_state = {
            key: result.get(key)
            for key in CLINICAL_STATE_KEYS
        }
        db.commit()
    except Exception:
        logger.exception("Agent failed for conversation %s", conversation.id)
        db.rollback()
        db.delete(user_message)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The doctor could not reply right now. Please try again.",
        )

    for agent_message in agent_messages:
        db.refresh(agent_message)

    return {
        "user_message": MessageResponse.model_validate(user_message),
        # Every reply of this turn, in order (two when the GP refers).
        "agent_messages": [MessageResponse.model_validate(m) for m in agent_messages],
        # The last reply, as before, for older clients.
        "agent_message": MessageResponse.model_validate(agent_messages[-1]),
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
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )

    return messages    