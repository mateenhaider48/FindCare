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
    "No specialty reference document is available for this field yet. "
    "Rely only on well-established, general medical knowledge, stay cautious, "
    "and do not state anything you are unsure of."
)


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else AGENTS_DIR / p


# Data folder of a specialty whose name differs from its folder.
_FOLDERS = {"gynecology": "gynaecology"}
_stores: dict[str, Chroma | None] = {}


def search(specialty: str, query: str, k: int = 4) -> list[Document]:
    """Top passages for a query from a specialty's book, [] if it has none.

    The same search the specialist agents run, for agents/eval.
    """
    if specialty not in _stores:
        folder = _resolve(f"data/{_FOLDERS.get(specialty, specialty)}/chroma_db")
        _stores[specialty] = (
            Chroma(persist_directory=str(folder), embedding_function=embeddings)
            if folder.exists() and any(folder.iterdir())
            else None
        )
    store = _stores[specialty]
    return store.similarity_search(query, k=k) if store and query else []
