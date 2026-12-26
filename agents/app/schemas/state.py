from typing import TypedDict,Annotated
from langgraph.graph.message import add_messages


def merge_symptoms(
    old: list[str],
    new: list[str]
) -> list[str]:
    return list(dict.fromkeys(old + new))


class MedicalState(TypedDict):
   
    messages : Annotated[list,add_messages]
    symptoms: Annotated[list[str], merge_symptoms]
    new_symptoms: list[str]
    duration: str | None
    severity: str | None
    associated_symptoms: list[str]
    red_flags: list[str]
    is_emergency: bool
    specialty: str | None
    # Specialty of the doctor the patient chose in the app, if any.
    preferred_specialty: str | None
    active_agent: str | None
    # Doctor in charge of the conversation before this turn ("general" or a
    # specialty), from the backend: who answered the last reply.
    current_specialty: str | None
    # Set by triage: who answers this turn, and the GP's referral words when
    # she hands the patient to a specialist this turn.
    responder: str | None
    handoff: str | None
    final_response: str | None
