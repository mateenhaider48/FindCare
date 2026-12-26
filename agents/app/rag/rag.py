"""Search a specialty's reference book: meaning and keywords together.

Each book is a Chroma vector store built from its PDF. A question is
answered from two searches merged by rank (reciprocal rank fusion):
- vector search finds passages that mean the same thing in other words;
- keyword search (BM25) finds passages that name the exact condition,
  medicine or test, which embeddings blur.
Measured on agents/eval, hybrid finds a relevant passage for 0.95 of the
questions against 0.86 for vector search alone.
"""

import re
import threading
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from rank_bm25 import BM25Okapi

# agents/ folder. Data paths such as "data/cardiology/chroma_db" are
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

# Candidates taken from each search before merging.
CANDIDATES = 20
# Chroma's L2 distance above which a vector match is too far from the
# question to help. Measured on agents/eval: at 1.2 four in five relevant
# passages are kept and four in five unrelated ones dropped. Depends on the
# embedding model: measure again when it changes.
MAX_DISTANCE = 1.2
# A keyword match must score at least this share of the best keyword match.
MIN_KEYWORD_SHARE = 0.75
# Reciprocal rank fusion constant (the usual value).
RRF_K = 60


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else AGENTS_DIR / p


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class Book:
    """One specialty's knowledge base, loaded on first use."""

    def __init__(self, folder: Path):
        self.store = Chroma(persist_directory=str(folder), embedding_function=embeddings)
        data = self.store.get(include=["documents", "metadatas"])
        self.passages = [
            Document(page_content=text, metadata=meta or {})
            for text, meta in zip(data["documents"], data["metadatas"])
        ]
        self.keywords = BM25Okapi([_words(p.page_content) for p in self.passages])

    def vector(self, query: str) -> list[Document]:
        return [
            doc
            for doc, distance in self.store.similarity_search_with_score(query, k=CANDIDATES)
            if distance <= MAX_DISTANCE
        ]

    def keyword(self, query: str) -> list[Document]:
        scores = self.keywords.get_scores(_words(query))
        top = sorted(range(len(scores)), key=lambda i: -scores[i])[:CANDIDATES]
        if not top or scores[top[0]] <= 0:
            return []
        floor = MIN_KEYWORD_SHARE * scores[top[0]]
        return [self.passages[i] for i in top if scores[i] >= floor]


# Data folder of a specialty whose name differs from its folder.
_FOLDERS = {"gynecology": "gynaecology"}
_books: dict[str, Book | None] = {}
_lock = threading.Lock()


def book(specialty: str) -> Book | None:
    """The specialty's book, or None if it has none."""
    with _lock:
        if specialty not in _books:
            folder = _resolve(f"data/{_FOLDERS.get(specialty, specialty)}/chroma_db")
            _books[specialty] = (
                Book(folder) if folder.exists() and any(folder.iterdir()) else None
            )
        return _books[specialty]


def search(specialty: str, query: str, k: int = 4) -> list[Document]:
    """Top passages for a query from a specialty's book.

    [] when nothing matches well enough, or the specialty has no book.
    The same search the specialists run.
    """
    b = book(specialty)
    if not b or not query.strip():
        return []

    fused: dict[str, float] = {}
    by_text: dict[str, Document] = {}
    for ranked in (b.vector(query), b.keyword(query)):
        for rank, doc in enumerate(ranked):
            text = doc.page_content
            fused[text] = fused.get(text, 0.0) + 1 / (RRF_K + rank)
            by_text.setdefault(text, doc)
    best = sorted(fused, key=lambda text: -fused[text])[:k]
    return [by_text[text] for text in best]
