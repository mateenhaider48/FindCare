"""Who answers this turn: the General Physician, a specialist, or emergency.

Like a clinic: every patient first sees the General Physician, who asks
about the problem. Once it clearly belongs to a specialty, she refers the
patient, and from then on that specialist answers. A patient who picked a
specialist in the app goes straight to that specialist. A possible emergency
always goes to the emergency doctor at once.
"""

import re

from langchain_core.messages import AIMessage

from agents.app.doctors import GENERAL_PHYSICIAN, doctor_name, field_of
from agents.app.graph.routers import SPECIALTY_NODES
from agents.app.schemas.state import MedicalState

# Common Roman Urdu words. A message with none of them is taken as English.
_ROMAN_URDU = re.compile(
    r"\b(hai|hain|hoon|hun|ho|mein|mujhe|mera|meri|mere|aap|ka|ki|ke|ko|se|"
    r"aur|nahi|nhi|kya|kab|bhi|raha|rahi|rahe|tha|thi|bohat|bahut|dard|"
    r"din|haan|jee|ji|bukhar|sar|pait|seene)\b",
    re.IGNORECASE,
)


def _latest_patient_text(state: MedicalState) -> str:
    for message in reversed(state.get("messages") or []):
        if not isinstance(message, AIMessage):
            return str(message.content)
    return ""


def _ready_to_refer(state: MedicalState) -> bool:
    """The GP has understood the problem well enough to hand it over.

    She has asked at least one question already, or the patient gave the
    duration up front. Until then she asks, as a GP would.
    """
    if not state.get("symptoms"):
        return False
    asked_before = any(isinstance(m, AIMessage) for m in state.get("messages") or [])
    return asked_before or bool(state.get("duration"))


def referral_note(specialty: str, patient_text: str) -> str:
    """The GP's words when she hands the patient to a specialist."""
    field = field_of(specialty)
    name = doctor_name(specialty)
    if _ROMAN_URDU.search(patient_text) or not patient_text.strip():
        who = f"hamare {field} specialist, {name}," if name else f"hamare {field} specialist"
        return (
            "Shukriya, main aap ki baat samajh gayi hoon. Aap ki takleef "
            f"{field} se related lagti hai, is liye main aap ko {who} ke paas "
            "refer kar rahi hoon. Woh ab aap se baat karenge."
        )
    who = f"our {field} specialist, {name}" if name else f"our {field} specialist"
    return (
        "Thank you, I understand. This sounds like something for "
        f"{who}, so I'm referring you now. They'll take it from here."
    )


def triage_node(state: MedicalState) -> dict:
    if state.get("is_emergency"):
        return {"responder": "emergency_medicine", "handoff": None}

    current = state.get("current_specialty") or state.get("preferred_specialty")
    if current and current != "general" and current in SPECIALTY_NODES:
        # A specialist already has this patient: they stay in charge.
        return {"responder": current, "handoff": None}

    target = state.get("specialty") or "general"
    if target != "general" and target in SPECIALTY_NODES and _ready_to_refer(state):
        return {
            "responder": target,
            "handoff": referral_note(target, _latest_patient_text(state)),
        }

    return {"responder": "general", "handoff": None}


def responder_node(state: MedicalState) -> str:
    """Graph node of the doctor triage chose."""
    return SPECIALTY_NODES.get(state.get("responder") or "general", "general_agent")


def handoff_intro(specialty: str) -> str:
    """Prompt lines for a specialist who has just been handed the patient."""
    name = doctor_name(specialty)
    field = field_of(specialty)
    urdu = f"Main {name} hoon, {field} specialist." if name else f"Main FindCare ka {field} specialist hoon."
    english = f"I'm {name}, the {field} specialist." if name else f"I'm FindCare's {field} specialist."
    return (
        f"The General Physician, {GENERAL_PHYSICIAN}, has just referred this "
        "patient to you. Begin with this one sentence introducing yourself: "
        f'"{urdu}" (or in English: "{english}"), with no other greeting. '
        "Then continue with the patient's problem using what they have "
        "already said."
    )
