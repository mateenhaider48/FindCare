import datetime
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from backend.app.core.security import get_current_user
from backend.app.db.database import SessionLocal, get_db
from backend.app.db.models.conversations import Conversation
from backend.app.db.models.messages import Message, MessageRole
from backend.app.db.models.users import User
from backend.app.schemas.messages import UserMessageCreate, MessageResponse

from langchain_core.messages import HumanMessage, AIMessage

from agents.app.graph.builder import app
from agents.app.graph.routers import SPECIALTY_NODES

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

def _own_conversation(db: Session, conversation_id: int, user: User) -> Conversation:
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id,
        )
        .first()
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return conversation


def _save_patient_message(db: Session, conversation: Conversation, content: str) -> Message:
    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=content,
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    return user_message


def _graph_state(db: Session, conversation: Conversation, preferred: str | None) -> dict:
    """The graph's input for this turn: history, what is known, who is in charge."""
    db_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )
    langchain_messages = [
        HumanMessage(content=m.content) if m.role == MessageRole.USER else AIMessage(content=m.content)
        for m in db_messages
    ]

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

    return {
        "messages": langchain_messages,
        "symptoms": list(known.get("symptoms") or []),
        "new_symptoms": [],
        "duration": known.get("duration"),
        "severity": known.get("severity"),
        "associated_symptoms": list(known.get("associated_symptoms") or []),
        "red_flags": list(known.get("red_flags") or []),
        "is_emergency": False,
        "specialty": None,
        "preferred_specialty": preferred,
        "current_specialty": current_specialty,
        "responder": None,
        "handoff": None,
        "active_agent": None,
        "final_response": None,
    }


def _save_replies(db: Session, conversation: Conversation, result: dict) -> list[Message]:
    """Save the turn's replies and what was learnt; raises if there is no reply.

    On a referral turn the GP's handover comes first, then the specialist's
    first answer; otherwise the one doctor's reply.
    """
    agent_response = (result.get("final_response") or "").strip()
    if not agent_response:
        raise RuntimeError("Agent returned an empty response")

    replies = []
    if result.get("handoff"):
        replies.append(("general", result["handoff"]))
    replies.append((result.get("responder") or "general", agent_response))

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
    conversation.clinical_state = {key: result.get(key) for key in CLINICAL_STATE_KEYS}
    db.commit()
    for agent_message in agent_messages:
        db.refresh(agent_message)
    return agent_messages


def _drop_unanswered(db: Session, conversation: Conversation, user_message: Message) -> None:
    """The agent or the save failed: remove the patient's message too, so the
    transcript never holds a question without an answer and the patient can
    simply send it again."""
    logger.exception("Agent failed for conversation %s", conversation.id)
    db.rollback()
    db.delete(user_message)
    db.commit()


NO_REPLY = "The doctor could not reply right now. Please try again."


def _turn_payload(user_message: Message, agent_messages: list[Message]) -> dict:
    return {
        "user_message": MessageResponse.model_validate(user_message),
        # Every reply of this turn, in order (two when the GP refers).
        "agent_messages": [MessageResponse.model_validate(m) for m in agent_messages],
        # The last reply, as before, for older clients.
        "agent_message": MessageResponse.model_validate(agent_messages[-1]),
    }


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
    conversation = _own_conversation(db, conversation_id, current_user)
    user_message = _save_patient_message(db, conversation, message_data.content)
    state = _graph_state(db, conversation, message_data.specialty)

    try:
        agent_messages = _save_replies(db, conversation, app.invoke(state))
    except Exception:
        _drop_unanswered(db, conversation, user_message)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=NO_REPLY,
        )

    return _turn_payload(user_message, agent_messages)


def _sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(jsonable_encoder(data))}\n\n"


@router.post("/{conversation_id}/messages/stream")
def stream_user_message(
    conversation_id: int,
    message_data: UserMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The same turn as POST /messages, sent as Server-Sent Events as it happens.

    Events, in order:
      doctor   {"specialty", "handoff"}  who answers; on a referral also the
                                         GP's handover text
      token    {"text"}                  the next piece of the doctor's reply
      done     the same body as POST /messages (the saved, cleaned replies)
      error    {"detail"}                nothing was saved; send it again
    """
    conversation = _own_conversation(db, conversation_id, current_user)
    user_message = _save_patient_message(db, conversation, message_data.content)
    state = _graph_state(db, conversation, message_data.specialty)
    conversation_id, user_message_id = conversation.id, user_message.id

    def events():
        # A session of its own: the request's session may already be closed
        # while the response streams.
        with SessionLocal() as session:
            conv = session.get(Conversation, conversation_id)
            patient_message = session.get(Message, user_message_id)
            result = dict(state)
            responder_node = None
            try:
                for mode, event in app.stream(state, stream_mode=["updates", "messages"]):
                    if mode == "updates":
                        for node, update in event.items():
                            result.update(update or {})
                            if node == "triage":
                                responder_node = SPECIALTY_NODES.get(result.get("responder") or "general")
                                yield _sse("doctor", {
                                    "specialty": result.get("responder") or "general",
                                    "handoff": result.get("handoff"),
                                })
                    else:
                        chunk, meta = event
                        if meta.get("langgraph_node") == responder_node and chunk.content:
                            yield _sse("token", {"text": chunk.content})
                agent_messages = _save_replies(session, conv, result)
            except Exception:
                _drop_unanswered(session, conv, patient_message)
                yield _sse("error", {"detail": NO_REPLY})
                return
            yield _sse("done", _turn_payload(patient_message, agent_messages))

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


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
    conversation = _own_conversation(db, conversation_id, current_user)

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )

    return messages    