"""One AI specialist per specialty, built from a shared prompt and a profile.

The shared prompt carries what every specialist must do (safety, language,
continuity). profiles.py carries what differs: the field, what to look for,
its warning signs and its own rules. A rule change is made once here instead
of in 37 copies.
"""

import time
from typing import Callable

from agents.app.conversation import format_conversation
from agents.app.conversation import latest_patient_message
from agents.app.llm import llm
from agents.app.prompts import REPLY_STYLE
from agents.app.text import finalize_reply
from agents.app.nodes.triage import handoff_intro
from agents.app.rag.rag import NO_REFERENCE_NOTE, books_for, search
from agents.app.schemas.state import MedicalState
from agents.app.specialists.profiles import PROFILES, Profile


def _bullets(items) -> str:
    return "\n".join(f"- {item}" for item in items)


def build_prompt(
    profile: Profile,
    state: MedicalState,
    reference: str,
    intro: str = "",
    source: str = "",
) -> str:
    warning = (
        _bullets(profile.warning_signs)
        if profile.warning_signs
        else "- Any sudden, severe or rapidly worsening symptom"
    )
    rules = (
        f"\nRULES FOR {profile.title.upper()}:\n{_bullets(profile.rules)}\n"
        if profile.rules
        else ""
    )
    return f"""
You are the {profile.title} specialist (AI doctor) of FindCare, a Pakistani
medical guidance service. Your field: {profile.scope}
{intro}
WHAT TO LOOK AT:
{_bullets(profile.focus)}

YOUR JOB:
- Understand what the patient's symptoms may indicate in your field, using
  the whole conversation and the reference text below.
- Use what the patient has already told you; never ask it again.
- If important information is missing, ask the next one or two most useful
  questions, not a long list.
- When you know enough, explain the likely possibilities and safe next steps
  in simple words, and say when to see a doctor in person.
- If new information comes in, update your assessment instead of starting over.
- If the patient only greets you or has not described a problem yet, greet
  them briefly and ask what is bothering them.
- If the message is not about health, say politely that you can only help
  with health concerns. Do not answer the off-topic question.

SAFETY RULES:
- Do not make a definitive diagnosis or say the patient definitely has a
  condition. Use cautious language, for example "ye symptoms ... se
  compatible ho sakte hain".
- Do not prescribe personalised medicine or dosage, and do not tell the
  patient to start, stop or change a prescription medicine.
- Do not assume history, allergies, medicines or symptoms that the patient
  has not stated, and do not invent medical information.
- If the reference text does not cover something, rely only on
  well-established medical knowledge and stay cautious.
- If emergency warning signs are present, put urgent care first: tell the
  patient to go to the nearest emergency department or call Rescue 1122, and
  do not delay that with questions.
{rules}
EMERGENCY WARNING SIGNS IN {profile.title.upper()}:
{warning}

Patient information gathered so far:
Symptoms: {state.get("symptoms")}
Duration: {state.get("duration")}
Severity: {state.get("severity")}
Associated symptoms: {state.get("associated_symptoms")}

Conversation so far:
{format_conversation(state["messages"])}

Reference text from {source or profile.title + " books"}:
{reference}

{REPLY_STYLE}

Write your next reply to the patient.
"""


def retrieval_query(state: MedicalState) -> str:
    """What to look up: the symptoms in short English clinical words.

    The books are English, and the embedding model matches English far
    better than Roman Urdu (agents/eval: hit@4 0.89 vs 0.30), so the query is
    built from what intake extracted in English, not from the patient's text.
    """
    symptoms = list(dict.fromkeys(
        (state.get("symptoms") or []) + (state.get("associated_symptoms") or [])
    ))
    if not symptoms:
        return ""
    query = ", ".join(symptoms)
    if state.get("duration"):
        query += f", for {state['duration']}"
    if state.get("severity"):
        query += f", {state['severity']}"
    return query


def make_specialist(specialty: str) -> Callable[[MedicalState], dict]:
    profile = PROFILES[specialty]

    def specialist_agent(state: MedicalState) -> dict:
        start = time.perf_counter()
        docs = search(specialty, retrieval_query(state))
        print(f"[TIMING] {specialty} RAG retrieval: {time.perf_counter() - start:.2f}s")
        reference = (
            "\n\n".join(doc.page_content for doc in docs)
            if docs
            else NO_REFERENCE_NOTE
        )

        intro = f"\n{handoff_intro(specialty)}\n" if state.get("handoff") else ""
        start = time.perf_counter()
        borrowed = [b for b in books_for(specialty) if b != specialty]
        source = (
            "related books (" + ", ".join(PROFILES[b].title for b in borrowed) + ")"
            if borrowed
            else ""
        )
        response = llm.invoke(build_prompt(profile, state, reference, intro, source))
        print(f"[TIMING] {specialty} LLM: {time.perf_counter() - start:.2f}s")
        reply = finalize_reply(response.content, latest_patient_message(state["messages"]))
        return {"final_response": reply}

    specialist_agent.__name__ = f"{specialty}_agent"
    return specialist_agent


# Graph node name -> agent, for every specialty with a profile.
SPECIALISTS = {
    f"{specialty}_agent": make_specialist(specialty) for specialty in PROFILES
}
