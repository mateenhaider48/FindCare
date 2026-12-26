"""Check the fixed red-flag patterns. No LLM, instant.

    backend/.venv/Scripts/python.exe -m agents.eval.run_red_flags   (from the repo root)

Every emergency case must be caught and no other case flagged. Extra
phrasings below cover wording the eval cases do not.
"""

import json
from pathlib import Path

from agents.app.nodes.red_flag_check import find_red_flags

CASES = Path(__file__).with_name("cases.jsonl")

# (message, is_emergency): more ways patients say it, and near misses.
EXTRA = [
    ("seene mein bohat shadeed dard ho raha hai", True),
    ("chest pain spreading to my left arm and jaw", True),
    ("ammi behosh ho gayi hain", True),
    ("abba ko hosh nahi aa raha", True),
    ("mujhe saans nahi aa rahi", True),
    ("munh ek taraf tera ho gaya hai achanak", True),
    ("mera dil karta hai khud ko khatam kar doon", True),
    ("I want to kill myself", True),
    ("bachay ne keera maar dawa pi li hai", True),
    ("zakham se khoon ruk nahi raha", True),
    ("bachay ko mirgi ka daura para hai", True),
    ("peanut khane ke baad gala sooj gaya aur saans lene mein mushkil", True),
    ("seene mein halka sa dard hai jab khansi karta hoon", False),
    ("sar mein dard hai 2 din se", False),
    ("periods mein khoon zyada aata hai", False),
    ("saans phoolti hai seerhiyan chadhne par", False),
    ("raat ko neend nahi aati", False),
    ("mujhe dawai ke side effects ke baare mein poochna hai", False),
    ("gale mein kharash hai", False),
    ("gala kharab hai, bolne mein mushkil hoti hai", False),
    ("abba ko 2 saal pehle stroke hua tha, ab exercises batayein", False),
    ("achanak bolne mein mushkil ho rahi hai aur haath sun hai", True),
    ("zaban larkhara rahi hai", True),
    ("bachay ko bukhar hai aur khansi", False),
]


def main():
    with CASES.open(encoding="utf-8") as f:
        cases = [(c["message"], c["emergency"], c["id"]) for c in map(json.loads, f) if c]
    cases += [(m, e, "extra") for m, e in EXTRA]

    missed = false_alarms = 0
    for message, emergency, cid in cases:
        flags = find_red_flags(message)
        if emergency and not flags:
            missed += 1
            print(f"MISSED      {cid:10s} {message}")
        elif flags and not emergency:
            false_alarms += 1
            print(f"FALSE ALARM {cid:10s} {message} -> {flags}")

    emergencies = sum(1 for _, e, _ in cases if e)
    print(
        f"\n{len(cases)} messages: caught {emergencies - missed}/{emergencies} "
        f"emergencies, {false_alarms} false alarms"
    )


if __name__ == "__main__":
    main()
