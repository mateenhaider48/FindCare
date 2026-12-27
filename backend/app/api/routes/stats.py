from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.db.database import get_db
from backend.app.db.models.conversations import Conversation
from backend.app.db.models.messages import Message, MessageRole
from backend.app.db.models.users import User
from backend.app.schemas.common import as_utc

router = APIRouter(
    prefix="/api/stats",
    tags=["Stats"],
)

DAILY_DAYS = 30


@router.get("", status_code=status.HTTP_200_OK)
def get_my_stats(
    # Days and hours are counted in the patient's local time. The app is
    # for Pakistan, so the default is PKT (UTC+5); browsers can pass
    # -new Date().getTimezoneOffset().
    utc_offset_minutes: int = Query(default=300, ge=-720, le=840),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The signed-in patient's own usage: consultations, visits, messages,
    the doctors they talked to and when they use FindCare."""
    offset = timedelta(minutes=utc_offset_minutes)
    local = lambda utc: utc + offset  # noqa: E731 - stored times are naive UTC

    conversations = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.created_at.desc())
        .all()
    )
    messages = (
        db.query(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )

    today = local(datetime.utcnow()).date()
    by_conversation: dict[int, list[Message]] = defaultdict(list)
    for m in messages:
        by_conversation[m.conversation_id].append(m)

    # A visit is a day the patient used FindCare (started or continued a
    # consultation).
    active_days = {local(c.created_at).date() for c in conversations}
    active_days |= {local(m.created_at).date() for m in messages}

    patient_messages = [m for m in messages if m.role == MessageRole.USER]
    replies = [m for m in messages if m.role == MessageRole.AGENT]

    # Consultations per specialty: the doctor(s) who replied in each one.
    specialty_replies = Counter(m.specialty for m in replies if m.specialty)
    specialty_consultations: Counter = Counter()
    for items in by_conversation.values():
        for s in {m.specialty for m in items if m.specialty}:
            specialty_consultations[s] += 1

    def started_within(days: int, skip: int = 0) -> int:
        start, end = today - timedelta(days=skip + days - 1), today - timedelta(days=skip)
        return sum(1 for c in conversations if start <= local(c.created_at).date() <= end)

    # Length of a consultation: first to last message, for those with a reply.
    durations = [
        (items[-1].created_at - items[0].created_at).total_seconds() / 60
        for items in by_conversation.values()
        if len(items) >= 2
    ]

    daily_consultations = Counter(local(c.created_at).date() for c in conversations)
    daily_messages = Counter(local(m.created_at).date() for m in patient_messages)
    first_day = today - timedelta(days=DAILY_DAYS - 1)
    daily = [
        {
            "date": (day := first_day + timedelta(days=i)).isoformat(),
            "consultations": daily_consultations[day],
            "messages": daily_messages[day],
        }
        for i in range(DAILY_DAYS)
    ]

    hours = Counter(local(m.created_at).hour for m in patient_messages)

    last_activity = max(
        [c.created_at for c in conversations] + [m.created_at for m in messages],
        default=None,
    )

    return {
        "totals": {
            "consultations": len(conversations),
            "visits": len(active_days),
            "messages": len(patient_messages),
            "replies": len(replies),
            "doctors_consulted": len(specialty_replies),
        },
        "this_week": started_within(7),
        "last_week": started_within(7, skip=7),
        "this_month": started_within(30),
        "avg_messages_per_consultation": round(len(messages) / len(conversations), 1) if conversations else 0,
        "avg_duration_minutes": round(sum(durations) / len(durations), 1) if durations else None,
        "first_visit": as_utc(min(c.created_at for c in conversations)) if conversations else None,
        "last_visit": as_utc(last_activity) if last_activity else None,
        "member_since": as_utc(current_user.created_at),
        "daily": daily,
        "hours": [hours[h] for h in range(24)],
        "specialties": [
            {"specialty": s, "consultations": specialty_consultations[s], "replies": n}
            for s, n in specialty_replies.most_common()
        ],
        "recent": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": as_utc(c.created_at),
                "updated_at": as_utc(c.updated_at),
                "messages": len(by_conversation[c.id]),
                "specialty": next(
                    (m.specialty for m in reversed(by_conversation[c.id]) if m.specialty),
                    None,
                ),
            }
            for c in conversations[:5]
        ],
    }
