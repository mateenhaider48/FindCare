"""The conversation as the doctors read it in their prompts."""

from langchain_core.messages import AIMessage

# Messages shown to a doctor: the last eight exchanges. Older turns cost
# tokens on every call (Groq's free tier allows 8000 a minute) and add little;
# what was learnt from them is in the symptoms gathered so far.
WINDOW = 16


def format_conversation(messages, window: int = WINDOW) -> str:
    """Plain "Patient: ..." / "Doctor: ..." lines, oldest first."""
    recent = list(messages or [])[-window:]
    lines = [
        f"{'Doctor' if isinstance(m, AIMessage) else 'Patient'}: {m.content}"
        for m in recent
    ]
    if len(messages or []) > window:
        lines.insert(0, "(earlier messages omitted)")
    return "\n".join(lines) or "(no messages yet)"


def latest_patient_message(messages) -> str:
    for message in reversed(list(messages or [])):
        if not isinstance(message, AIMessage):
            return str(message.content)
    return ""
