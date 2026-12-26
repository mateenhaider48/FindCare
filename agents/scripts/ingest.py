"""Build a specialty's knowledge base (Chroma index) from its PDF book.

    backend/.venv/Scripts/python.exe -m agents.scripts.ingest                 all books
    backend/.venv/Scripts/python.exe -m agents.scripts.ingest cardiology ent  some books
    options: --model NAME  embedding model (default: the one rag.py uses)
             --index NAME  folder to write inside data/<book>/ (default chroma_db)

Run from the repo root. Each book lives in agents/data/<folder>/<folder>.pdf.
The index is built in a temporary folder and swapped in only when complete,
so a failed run never leaves a half-built index behind. index.json in the
index records the embedding model, so searches embed questions the same way.

Cleaning, so the doctors get text rather than layout:
- pages that are the book's index, contents or reference lists are skipped;
- running headers and footers (short lines repeated on many pages), page
  numbers and figure axis ticks are removed;
- words split across lines are joined and lines merged into paragraphs.
Each passage keeps the book title and the printed page number.
"""

import argparse
import gc
import json
import logging
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

from chromadb.api.client import SharedSystemClient
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from agents.app.rag.rag import AGENTS_DIR, DEFAULT_MODEL, INDEX_INFO, embedding_model

DATA = AGENTS_DIR / "data"
# pypdf warns about every font it cannot fully decode; the text is fine.
logging.getLogger("pypdf").setLevel(logging.ERROR)
CHUNK_SIZE = 900
CHUNK_OVERLAP = 150

# "aortic stenosis  146, 149–52" : an index or contents entry.
_INDEX_LINE = re.compile(r"[a-z].*\s\d+(\s*[–-]\s*\d+)?(,\s*\d+(\s*[–-]\s*\d+)?)*\s*$", re.I)
# A line with no words: page numbers, roman numerals, axis ticks ("180 –").
_NO_WORDS = re.compile(r"^[\divxlcdm\s.,;:–—\-%/()]*$", re.I)
_REFERENCE_LINE = re.compile(r"(\bet al\b|\bdoi\b|\d{4};\s*\d+|\bpp?\.\s*\d)", re.I)


def _skip_page(lines: list[str]) -> bool:
    words = [l for l in lines if not _NO_WORDS.match(l)]
    if sum(len(l) for l in words) < 200:
        return True
    if sum(bool(_INDEX_LINE.match(l)) for l in words) > 0.5 * len(words):
        return True  # index or table of contents
    if sum(bool(_REFERENCE_LINE.search(l)) for l in words) > 0.4 * len(words):
        return True  # reference list
    return False


def clean_pages(pages: list[Document]) -> list[Document]:
    split = [[l.strip() for l in p.page_content.splitlines() if l.strip()] for p in pages]
    # Short lines on more than 3% of pages (at least 4) are headers/footers.
    seen = Counter(l for lines in split for l in set(lines) if len(l) < 60)
    repeated = {l for l, n in seen.items() if n >= max(4, 0.03 * len(pages))}

    cleaned = []
    for page, lines in zip(pages, split):
        if _skip_page(lines):
            continue
        kept = [l for l in lines if l not in repeated and not _NO_WORDS.match(l)]
        text = "\n".join(kept)
        text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # re-join hyphenated words
        text = re.sub(r"\s*\n\s*", " ", text)
        text = re.sub(r"\s{2,}", " ", text).strip()
        if len(text) < 200:
            continue
        cleaned.append(Document(page_content=text, metadata=page.metadata))
    return cleaned


def build(folder: Path, model: str, index: str) -> int:
    pdf = folder / f"{folder.name}.pdf"
    started = time.perf_counter()
    pages = PyPDFLoader(str(pdf)).load()
    title = (pages[0].metadata.get("title") or "").strip() if pages else ""
    if not title or len(title) < 4 or title.lower().endswith((".doc", ".pdf", ".indd")):
        title = folder.name.replace("_", " ").title()

    passages = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    ).split_documents(clean_pages(pages))
    for p in passages:
        p.metadata = {
            "book": title,
            "specialty": folder.name,
            "page": str(p.metadata.get("page_label") or p.metadata.get("page", "")),
        }

    target = folder / index
    tmp = folder / f"{index}.building"
    shutil.rmtree(tmp, ignore_errors=True)
    store = Chroma(persist_directory=str(tmp), embedding_function=embedding_model(model))
    for i in range(0, len(passages), 256):
        store.add_documents(passages[i:i + 256])
    (tmp / INDEX_INFO).write_text(json.dumps({"model": model, "passages": len(passages)}))
    # Close Chroma's database so Windows lets the folder be renamed.
    store._client._system.stop()
    SharedSystemClient.clear_system_cache()
    del store
    gc.collect()

    shutil.rmtree(target, ignore_errors=True)
    tmp.rename(target)
    print(
        f"{folder.name:20s} {len(pages):5d} pages -> {len(passages):5d} passages "
        f"({time.perf_counter() - started:.0f}s)",
        flush=True,
    )
    return len(passages)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("books", nargs="*", help="data folder names; default all")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--index", default="chroma_db")
    args = ap.parse_args()

    folders = [DATA / b for b in args.books] if args.books else sorted(
        f for f in DATA.iterdir() if (f / f"{f.name}.pdf").exists()
    )
    missing = [f.name for f in folders if not (f / f"{f.name}.pdf").exists()]
    if missing:
        sys.exit(f"No PDF for: {', '.join(missing)}")
    total = sum(build(f, args.model, args.index) for f in folders)
    print(f"done: {len(folders)} books, {total} passages, model {args.model}")


if __name__ == "__main__":
    main()
