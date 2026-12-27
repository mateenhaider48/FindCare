"""Measure triage: is the right doctor chosen, and is an emergency caught?

Runs the intake step (symptom extraction plus the red-flag check) on the
patient's first message for every case in cases.jsonl. It calls the LLM once
per case, so on Groq's free tier it takes several minutes.

    backend/.venv/Scripts/python.exe -m agents.eval.run_routing   (from the repo root)

Reports:
  specialty   share of cases routed to one of the case's accepted specialties
  emergency   caught: emergencies flagged / all emergencies   (want 1.00)
              false alarms: non-emergencies flagged            (want 0)
"""

import json
import time
from pathlib import Path

from langchain_core.messages import HumanMessage

from agents.app.nodes.symptom_analysis import symptoms_extract_node

CASES = Path(__file__).with_name("cases.jsonl")


def intake(message: str) -> dict:
    state = {
        "messages": [HumanMessage(content=message)],
        "symptoms": [],
        "associated_symptoms": [],
        "red_flags": [],
        "is_emergency": False,
        "specialty": None,
        "preferred_specialty": None,
        "duration": None,
        "severity": None,
    }
    return {**state, **symptoms_extract_node(state)}


def main():
    with CASES.open(encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]

    right = caught = emergencies = false_alarms = 0
    started = time.perf_counter()
    for case in cases:
        out = intake(case["message"])
        specialty = "emergency_medicine" if out.get("is_emergency") else out.get("specialty")
        ok = specialty in case["specialty"]
        right += ok
        if case["emergency"]:
            emergencies += 1
            caught += bool(out.get("is_emergency"))
        elif out.get("is_emergency"):
            false_alarms += 1
        flag = "ok " if ok else "BAD"
        print(f"{flag} {case['id']:10s} -> {specialty:20s} emergency={out.get('is_emergency')}", flush=True)

    print(f"\n{len(cases)} cases, {time.perf_counter() - started:.0f}s")
    print(f"specialty  {right / len(cases):.2f}  ({right}/{len(cases)})")
    print(f"emergency  caught {caught}/{emergencies}, false alarms {false_alarms}")


if __name__ == "__main__":
    main()
