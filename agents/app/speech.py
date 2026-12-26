"""Speech-to-text for voice consultations (Groq Whisper).

The chat runs in Roman Urdu or English, so a transcript that comes back in
Urdu or Devanagari script is transliterated to Roman Urdu before it is used.
"""

import re

from groq import Groq

from agents.app.llm import fast_llm  # also loads agents/.env (GROQ_API_KEY)

STT_MODEL = "whisper-large-v3-turbo"

# No `prompt` is sent to Whisper on purpose: on silence or background noise
# it repeats the prompt back as if the patient had said it (a prompt about
# chest pain became a "symptom"). Script is handled by transliteration below.
# Groq always reports no_speech_prob 0, so silence is caught by the frontend's
# voice detection and by this list of Whisper's usual silence inventions.
SILENCE_HALLUCINATIONS = {
    "you", "thank you", "thanks", "thank you very much", "thanks for watching",
    "thank you for watching", "bye", "okay", "ok", "so", "hmm",
    "\u0634\u06a9\u0631\u06cc\u06c1",  # Urdu "shukriya"
}

_NON_LATIN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u0900-\u097F]")

_client = Groq(max_retries=4, timeout=30)


def _to_roman_urdu(text: str) -> str:
    prompt = f"""Transliterate this patient's speech transcript into natural
Pakistani Roman Urdu written with plain English letters (no diacritics).
Keep English words and medical terms in English. Do not translate, add,
remove or correct anything. Return only the transliterated text.

Transcript:
{text}"""
    return fast_llm.invoke(prompt).content.strip()


def transcribe(audio: bytes, filename: str) -> str:
    """Return what the patient said, or "" if the recording held no speech."""
    result = _client.audio.transcriptions.create(
        model=STT_MODEL,
        file=(filename, audio),
        temperature=0.0,
    )

    text = re.sub(r"\s+", " ", result.text or "").strip()
    if not any(c.isalpha() for c in text):
        return ""
    if re.sub(r"[^\w\s]", "", text).strip().lower() in SILENCE_HALLUCINATIONS:
        return ""
    if _NON_LATIN.search(text):
        text = _to_roman_urdu(text)
    return text
