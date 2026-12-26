from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# agents/.env ka exact path
BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")


_COMMON = dict(
    model="openai/gpt-oss-120b",
    temperature=0.2,
    # One patient turn makes 3 LLM calls (extraction, specialist, response).
    # Groq's free tier allows 8000 tokens/minute, so a 429 is common: the
    # client retries with backoff, honouring Groq's retry-after header.
    max_retries=6,
    timeout=60,
)

# Specialists: the medical reasoning, so the model thinks at medium effort.
llm = ChatGroq(**_COMMON, reasoning_effort="medium")

# Extraction and rewriting: simple tasks. Low effort spends far fewer
# reasoning tokens, so a turn is faster and stays under the rate limit.
fast_llm = ChatGroq(**_COMMON, reasoning_effort="low")
