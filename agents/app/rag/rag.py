"""Search a specialty's reference book: meaning and keywords together.

Each book is a Chroma vector store built from its PDF. A question is
answered from two searches merged by rank (reciprocal rank fusion):
- vector search finds passages that mean the same thing in other words;
- keyword search (BM25) finds passages that name the exact condition,
  medicine or test, which embeddings blur.
Measured on agents/eval, hybrid finds a relevant passage for 0.95 of the
questions against 0.86 for vector search alone.
"""

import json
import os
import re
import threading
import time
from functools import cache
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

# Embedding model of an index without index.json (built before ingest.py).
LEGACY_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
# Model ingest.py builds new indexes with.
DEFAULT_MODEL = LEGACY_MODEL
# Written by ingest.py into each index: {"model": ..., "passages": ...}.
INDEX_INFO = "index.json"
# Index folder inside each book's data folder (another one for experiments).
INDEX_DIR = os.getenv("FINDCARE_INDEX", "chroma_db")

# BGE models embed a question with this instruction in front of it.
_QUERY_PROMPTS = {
    "BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: ",
    "BAAI/bge-base-en-v1.5": "Represent this sentence for searching relevant passages: ",
}


@cache
def embedding_model(name: str) -> HuggingFaceEmbeddings:
    prompt = _QUERY_PROMPTS.get(name)
    return HuggingFaceEmbeddings(
        model=name,
        encode_kwargs={"normalize_embeddings": True},
        query_encode_kwargs={"normalize_embeddings": True, **({"prompt": prompt} if prompt else {})},
    )


NO_REFERENCE_NOTE = (
    "No reference passage matched this question. "
    "Rely only on well-established, general medical knowledge, stay cautious, "
    "and do not state anything you are unsure of."
)

# Candidates taken from each search before merging.
CANDIDATES = 20
# Chroma's (squared L2) distance above which a vector match is too far from
# the question to help, per embedding model. Measured on agents/eval: for
# MiniLM at 1.2 four in five relevant passages are kept and four in five
# unrelated ones dropped. Measure again for a new model.
MAX_DISTANCE = {LEGACY_MODEL: 1.2}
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
        info = folder / INDEX_INFO
        self.model = json.loads(info.read_text())["model"] if info.exists() else LEGACY_MODEL
        self.max_distance = MAX_DISTANCE.get(self.model, 1.2)
        self.store = Chroma(
            persist_directory=str(folder), embedding_function=embedding_model(self.model)
        )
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
            if distance <= self.max_distance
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

# Specialties without a book of their own read the closest ones.
BORROWED: dict[str, tuple[str, ...]] = {
    "addiction_medicine": ("psychiatry",),
    "andrology": ("urology",),
    "clinical_psychology": ("psychiatry",),
    "emergency_medicine": ("cardiology", "pulmonology", "neurology"),
    "general_surgery": ("gastroenterology", "vascular_surgery"),
    "geriatrics": ("neurology", "cardiology"),
    "neonatology": ("pediatrics",),
    "nutrition": ("endocrinology", "gastroenterology"),
    "obstetrics": ("gynecology",),  # the gynaecology book covers pregnancy
    "pain_medicine": ("orthopedics", "rheumatology", "neurology"),
    "rehabilitation": ("orthopedics", "neurology"),
    "sleep_medicine": ("pulmonology", "psychiatry", "neurology"),
}
_books: dict[str, Book | None] = {}
_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def book(specialty: str) -> Book | None:
    """The specialty's book, or None if it has none.

    Each book loads once; a search waits only for its own book.
    """
    if specialty in _books:
        return _books[specialty]
    with _locks_guard:
        lock = _locks.setdefault(specialty, threading.Lock())
    with lock:
        if specialty not in _books:
            folder = _resolve(f"data/{_FOLDERS.get(specialty, specialty)}/{INDEX_DIR}")
            _books[specialty] = (
                Book(folder) if folder.exists() and any(folder.iterdir()) else None
            )
    return _books[specialty]


def books_for(specialty: str) -> list[str]:
    """The specialties whose books answer for this one: its own, else borrowed."""
    if book(specialty):
        return [specialty]
    return [s for s in BORROWED.get(specialty, ()) if book(s)]


def search(specialty: str, query: str, k: int = 4) -> list[Document]:
    """Top passages for a query from a specialty's book (or borrowed books).

    [] when nothing matches well enough, or there is no book to read.
    The same search the specialists run.
    """
    if not query.strip():
        return []
    lists = []
    for name in books_for(specialty):
        b = book(name)
        lists += [b.vector(query), b.keyword(query)]

    fused: dict[str, float] = {}
    by_text: dict[str, Document] = {}
    for ranked in lists:
        for rank, doc in enumerate(ranked):
            text = doc.page_content
            fused[text] = fused.get(text, 0.0) + 1 / (RRF_K + rank)
            by_text.setdefault(text, doc)
    best = sorted(fused, key=lambda text: -fused[text])[:k]
    return [by_text[text] for text in best]


def warm_up() -> None:
    """Load every book in a background thread.

    Opening a book builds its keyword index, which takes seconds for the
    big ones; done at startup, no patient waits for it.
    """
    def load_all():
        started = time.perf_counter()
        folders = [f for f in (AGENTS_DIR / "data").iterdir() if f.is_dir()]
        names = {folder: specialty for specialty, folder in _FOLDERS.items()}
        for f in sorted(folders):
            book(names.get(f.name, f.name))
        print(f"[rag] {len(folders)} books ready in {time.perf_counter() - started:.0f}s", flush=True)

    threading.Thread(target=load_all, name="rag-warm-up", daemon=True).start()
