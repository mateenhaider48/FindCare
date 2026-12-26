"""Reply text: plain, and in the patient's script.

Used for every doctor reply before it is saved, shown and read aloud, and
for voice transcripts.
"""

import re
import unicodedata

from agents.app.llm import fast_llm

# Urdu/Arabic and Devanagari letters.
NON_LATIN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u0900-\u097F]")

_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+"
)
_LATIN_TYPOGRAPHY = str.maketrans({
    "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-",
    "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"',
    "\u201d": '"', "\u2026": "...", "\u00a0": " ", "\u202f": " ",
})


def clean_reply(text: str) -> str:
    """Plain text for the chat bubble and for text-to-speech.

    Drops emoji and markdown. In Latin-script replies (English, Roman Urdu)
    also drops diacritics ("bukhār" -> "bukhar") and fancy punctuation.
    Urdu-script replies are left as they are apart from emoji and markdown.
    """
    text = _EMOJI.sub("", text)
    text = re.sub(r"[*_#`]+", "", text)

    letters = [c for c in text if c.isalpha()]
    latin = sum(1 for c in letters if c.isascii() or "LATIN" in unicodedata.name(c, ""))
    if letters and latin / len(letters) > 0.8:
        text = text.translate(_LATIN_TYPOGRAPHY)
        text = "".join(
            c for c in unicodedata.normalize("NFKD", text)
            if not unicodedata.combining(c)
        )

    return re.sub(r"\s+", " ", text).strip()


def to_roman_urdu(text: str, what: str = "patient's speech transcript") -> str:
    """Transliterate Urdu or Devanagari script into Roman Urdu (one LLM call)."""
    prompt = f"""Transliterate this {what} into natural Pakistani Roman Urdu
written with plain English letters (no diacritics). Keep English words and
medical terms in English. Text already in English letters stays as it is.
If an Urdu-script part only repeats what the English-letter part already
says, drop the repetition. Do not otherwise add, remove or correct anything.
Return only the resulting text.

Text:
{text}"""
    return fast_llm.invoke(prompt).content.strip()


def finalize_reply(reply: str, patient_text: str) -> str:
    """The reply as it is shown and spoken: plain text in the patient's script.

    Models sometimes slip into Urdu script mid-reply although the patient
    writes in English letters; such a reply is transliterated.
    """
    reply = clean_reply(reply)
    if NON_LATIN.search(reply) and not NON_LATIN.search(patient_text):
        reply = clean_reply(to_roman_urdu(reply, "doctor's reply"))
    return reply
