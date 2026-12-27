
import json
import re

from agents.app.conversation import format_conversation, latest_patient_message
from agents.app.llm import fast_llm as llm
from agents.app.nodes.red_flag_check import find_red_flags
from agents.app.schemas.state import MedicalState


from agents.app.graph.routers import SPECIALTY_NODES
from agents.app.specialists.profiles import PROFILES

# Every specialty the router can send to a graph node.
ALLOWED_SPECIALTIES = set(SPECIALTY_NODES)

# What each specialty covers, so intake routes by meaning, not by name alone.
SPECIALTY_GUIDE = "\n".join(
    [
        "- general: general medicine: fever, cough, cold, flu, body aches, "
        "weakness, mild stomach upset, headache; greetings; unclear or "
        "non-health messages",
    ]
    + [f"- {name}: {profile.scope}" for name, profile in sorted(PROFILES.items())]
)


def _fallback_specialty(state: MedicalState) -> str:
    """The patient's chosen doctor's specialty, else the last one, else general."""
    for specialty in (state.get("preferred_specialty"), state.get("specialty")):
        if isinstance(specialty, str) and specialty in ALLOWED_SPECIALTIES:
            return specialty
    return "general"


def _parse_json(content: str) -> dict:
    """LLM output se JSON safely parse karo."""
    content = content.strip()
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    try:
        data = json.loads(content)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _string_list(value) -> list[str]:
    if not isinstance(value, list):
        return []

    return list(dict.fromkeys(
        item.strip()
        for item in value
        if isinstance(item, str) and item.strip()
    ))


def _extract(state: MedicalState) -> dict:
    messages = state.get("messages", [])

    if not messages:
        return {
            "specialty": _fallback_specialty(state),
            "active_agent": f"{_fallback_specialty(state)}_agent",
        }

    last_message = latest_patient_message(messages)
    conversation_history = format_conversation(messages)

    prompt = f"""
You are a medical intake and specialty-routing assistant.

Analyze the patient's latest message using the conversation history.
Extract only information stated or clearly confirmed by the patient.
Do not diagnose, prescribe, or invent patient information.

Return ONE valid JSON object with exactly these keys:
{{
  "symptoms": [],
  "duration": null,
  "severity": null,
  "associated_symptoms": [],
  "red_flags": [],
  "is_emergency": false,
  "specialty": "general"
}}

Rules:
- Write symptoms, duration, severity, associated_symptoms and red_flags in
  short English clinical words (e.g. "chest pain", "2 weeks", "severe"),
  whatever language the patient uses.
- symptoms: main symptoms reported or clearly confirmed.
- duration: string or null.
- severity: string or null.
- associated_symptoms: list of additional reported symptoms.
- red_flags: list of explicitly reported potentially serious warning signs.
- is_emergency: true only if clear emergency warning signs are described.
  Do not treat false as proof that an emergency is absent.
- specialty: select exactly one specialty from the allowed list below.
- For possible poisoning or overdose, choose toxicology or emergency_medicine
  according to the immediate concern.
- For potentially life-threatening symptoms, prioritize emergency_medicine.
- Choose the specialty whose field the main complaint belongs to, using
  the descriptions below. A complaint that names an organ or a diagnosed
  condition (kidneys, liver, pregnancy, a medicine, a lump) belongs to that
  field. Choose general only for general-medicine complaints or when the
  complaint does not clearly fit one field.
- Use conversation history to understand short replies such as "haan",
  "nahi", "yehi", or answers to earlier questions.
- Do not treat an assistant's question as a symptom confirmed by the patient.
- Do not repeat an old symptom as a new symptom unless the latest message
  confirms it or provides relevant new information.
- Return JSON only, with no markdown or explanation.

Allowed specialties (name: what it covers):
{SPECIALTY_GUIDE}

Already recorded from earlier turns (do not repeat these, even in other
words; add only what is new):
Symptoms: {state.get("symptoms") or []}
Duration: {state.get("duration")}
Severity: {state.get("severity")}
Associated symptoms: {state.get("associated_symptoms") or []}

Conversation history (latest messages):
{conversation_history}

Latest patient message:
{last_message}
"""

    response = llm.invoke(prompt)
    data = _parse_json(response.content)

    # Invalid output: preserve existing state and use safe routing fallback.
    # This fallback is NOT an emergency assessment.
    if not data or not isinstance(data.get("is_emergency"), bool):
        return {
            "specialty": _fallback_specialty(state),
            "active_agent": f"{_fallback_specialty(state)}_agent",
            "is_emergency": state.get("is_emergency", False),
        }

    old_symptoms = _string_list(state.get("symptoms", []))
    extracted_symptoms = _string_list(data.get("symptoms", []))

    all_symptoms = list(dict.fromkeys(old_symptoms + extracted_symptoms))
    new_symptoms = [
        item for item in extracted_symptoms
        if item not in old_symptoms
    ]

    old_associated = _string_list(state.get("associated_symptoms", []))
    extracted_associated = _string_list(data.get("associated_symptoms", []))
    associated_symptoms = list(dict.fromkeys(
        old_associated + extracted_associated
    ))

    old_red_flags = _string_list(state.get("red_flags", []))
    extracted_red_flags = _string_list(data.get("red_flags", []))
    red_flags = list(dict.fromkeys(old_red_flags + extracted_red_flags))

    specialty = data.get("specialty")
    if not isinstance(specialty, str):
        specialty = "general"

    specialty = specialty.strip().lower()
    if specialty not in ALLOWED_SPECIALTIES:
        specialty = "general"
    if specialty == "general" and (old_symptoms or extracted_symptoms):
        # Symptoms that point to no particular field: stay with the doctor the
        # patient chose, if they chose one. With no symptoms at all (a
        # greeting) the general node greets and asks what is wrong instead of
        # a specialist guessing at symptoms the patient never mentioned.
        specialty = _fallback_specialty(state)

    duration = data.get("duration")
    if not isinstance(duration, str) or not duration.strip():
        duration = state.get("duration")

    severity = data.get("severity")
    if not isinstance(severity, str) or not severity.strip():
        severity = state.get("severity")

    is_emergency = (
        state.get("is_emergency", False)
        or data["is_emergency"]
    )

    return {
        "symptoms": all_symptoms,
        "new_symptoms": new_symptoms,
        "duration": duration,
        "severity": severity,
        "associated_symptoms": associated_symptoms,
        "red_flags": red_flags,
        "is_emergency": is_emergency,
        "specialty": specialty,
        "active_agent": f"{specialty}_agent",
    }


def symptoms_extract_node(state: MedicalState) -> dict:
    """LLM intake, with the fixed red-flag check on top.

    A clear warning sign in the patient's latest message makes it an
    emergency even if the LLM missed it or could not be reached.
    """
    result = _extract(state)
    flags = find_red_flags(latest_patient_message(state.get("messages")))
    if flags:
        result["is_emergency"] = True
        result["red_flags"] = list(dict.fromkeys(
            (result.get("red_flags") or state.get("red_flags") or []) + flags
        ))
    return result
