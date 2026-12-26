"""Measure how well the knowledge base finds the right passages.

No LLM calls, so it is free and takes about a minute. For every case in
cases.jsonl that names relevant keywords, it asks the retriever of the case's
specialty for the top passages and counts a passage as relevant when it
contains one of the keywords. Keyword matching is a rough stand-in for a
human judging relevance, but it is the same yardstick for every version, so
the change between versions is what to read.

    backend/.venv/Scripts/python.exe -m agents.eval.run_retrieval            (from the repo root)
    backend/.venv/Scripts/python.exe -m agents.eval.run_retrieval --verbose

Reports, for the English symptom query (what the agents search with) and for
the patient's own Roman Urdu words:
  hit@4   share of cases with at least one relevant passage in the top 4
  p@4     share of the top 4 passages that are relevant
  mrr     1 / rank of the first relevant passage, averaged
  noise   unrelated passages handed to the doctor per question (lower is
          better: they cost tokens and can mislead)
"""

import argparse
import json
import time
from pathlib import Path

from agents.app.rag.rag import search

CASES = Path(__file__).with_name("cases.jsonl")
K = 4


def load_cases():
    with CASES.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def score(texts: list[str], keywords: list[str]):
    rel = [any(k in t.lower() for k in keywords) for t in texts]
    first = next((i for i, r in enumerate(rel) if r), None)
    return {
        "hit": float(any(rel)),
        "p": sum(rel) / K,
        "rr": 0.0 if first is None else 1 / (first + 1),
        "noise": len(rel) - sum(rel),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    cases = [c for c in load_cases() if c["relevant"]]
    totals = {"query": [], "message": []}
    started = time.perf_counter()
    for case in cases:
        specialty = case["specialty"][0]
        for field in totals:
            docs = search(specialty, case[field], k=K)
            s = score([d.page_content for d in docs], case["relevant"])
            totals[field].append(s)
            if args.verbose and field == "query":
                mark = "ok " if s["hit"] else "MISS"
                print(f"{mark} {case['id']:10s} p@4={s['p']:.2f}  {case[field]}")

    print(f"\n{len(cases)} cases, {time.perf_counter() - started:.1f}s")
    for field, rows in totals.items():
        n = len(rows)
        label = "English query" if field == "query" else "Roman Urdu text"
        print(
            f"{label:16s} hit@4={sum(r['hit'] for r in rows) / n:.2f}  "
            f"p@4={sum(r['p'] for r in rows) / n:.2f}  "
            f"mrr={sum(r['rr'] for r in rows) / n:.2f}  "
            f"noise={sum(r['noise'] for r in rows) / n:.2f}"
        )


if __name__ == "__main__":
    main()
