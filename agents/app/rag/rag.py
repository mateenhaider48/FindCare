from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

# agents/ folder. Data paths such as "data/cardiology/cardiology.pdf" are
# resolved against it, so the agents work whether they are started from
# agents/ (CLI) or from the repo root (the backend).
AGENTS_DIR = Path(__file__).resolve().parents[2]

load_dotenv(AGENTS_DIR / ".env")

embeddings = HuggingFaceEmbeddings(
    model="sentence-transformers/all-MiniLM-L6-v2"
)


NO_REFERENCE_NOTE = (
    "No reference passage matched this question. "
    "Rely only on well-established, general medical knowledge, stay cautious, "
    "and do not state anything you are unsure of."
)


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else AGENTS_DIR / p


# Data folder of a specialty whose name differs from its folder.
_FOLDERS = {"gynecology": "gynaecology"}
_stores: dict[str, Chroma | None] = {}


# Chroma's L2 distance above which a passage is too far from the question
# to help. Measured on agents/eval: at 1.2 four in five relevant passages are
# kept and four in five unrelated ones dropped. Depends on the embedding
# model: measure again when it changes.
MAX_DISTANCE = 1.2


def search(specialty: str, query: str, k: int = 4) -> list[Document]:
    """Top passages for a query from a specialty's book.

    Only passages close enough to the query count; [] when none are, or when
    the specialty has no book. The same search the specialists run.
    """
    if specialty not in _stores:
        folder = _resolve(f"data/{_FOLDERS.get(specialty, specialty)}/chroma_db")
        _stores[specialty] = (
            Chroma(persist_directory=str(folder), embedding_function=embeddings)
            if folder.exists() and any(folder.iterdir())
            else None
        )
    store = _stores[specialty]
    if not store or not query.strip():
        return []
    return [
        doc
        for doc, distance in store.similarity_search_with_score(query, k=k)
        if distance <= MAX_DISTANCE
    ]
