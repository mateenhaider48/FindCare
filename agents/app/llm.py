from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# agents/.env ka exact path
BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")


# Groq's free tier allows each model 100 requests a day and 8000 tokens a
# minute, counted per model. So the work is spread: the doctors think with
# the large model and intake runs on a small one, and when a model is out of
# requests (or keeps failing) the next model in its chain answers instead.
# Two quick retries cover a short per-minute limit before falling back.
_COMMON = dict(temperature=0.2, max_retries=2, timeout=60)

BIG = "openai/gpt-oss-120b"
SMALL = "openai/gpt-oss-20b"
QWEN = "qwen/qwen3.8-27b"


def _gpt_oss(model: str, effort: str) -> ChatGroq:
    return ChatGroq(model=model, reasoning_effort=effort, **_COMMON)


def _qwen() -> ChatGroq:
    # Qwen thinks before answering; keep the thinking out of the reply.
    return ChatGroq(model=QWEN, reasoning_format="hidden", **_COMMON)


# Doctors: the medical reasoning, at medium effort.
llm = _gpt_oss(BIG, "medium").with_fallbacks([_qwen(), _gpt_oss(SMALL, "medium")])

# Intake (symptom extraction, routing) and small rewriting jobs: low effort
# spends far fewer reasoning tokens, so a turn is faster.
fast_llm = _gpt_oss(SMALL, "low").with_fallbacks([_qwen(), _gpt_oss(BIG, "low")])
