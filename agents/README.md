# FindCare agents

The AI doctors: a LangGraph graph that the backend runs once per patient
message (`agents.app.graph.builder.app`).

## How a turn works

1. **Intake** (`nodes/symptom_analysis.py`): an LLM reads the latest
   messages and extracts symptoms, duration, severity and the specialty, in
   English. A fixed pattern check (`nodes/red_flag_check.py`) marks clear
   emergencies (chest pain with warning signs, stroke signs, overdose,
   suicidal thoughts and others) even if the LLM misses them.
2. **Triage** (`nodes/triage.py`) decides who answers:
   - a possible emergency goes to the emergency doctor;
   - a specialist already in charge keeps the patient;
   - otherwise the General Physician, Dr. Ayesha Khan, sees the patient.
     Once she has asked at least once and intake points to a specialty, she
     refers the patient, and the specialist introduces themselves in the
     same turn. A patient who picked a specialist in the app starts there.
3. **The doctor** answers: the GP (`nodes/general_node.py`) or one of 37
   specialists built from one shared prompt (`specialists/specialist.py`)
   and a profile per field (`specialists/profiles.py`: scope, what to look
   at, warning signs, the field's own rules). Reply rules shared by all
   doctors are in `prompts.py`; `text.py` cleans the reply and keeps it in
   the patient's script.

The backend passes in the conversation, the doctor in charge and what is
already known (`clinical_state`), saves the replies (two on a referral) and
can stream them (`POST /api/conversations/{id}/messages/stream`).

## Knowledge base (RAG)

Each specialty with a book has `data/<folder>/<folder>.pdf` and its index
`data/<folder>/chroma_db/`. `data/` is not in git: copy it from a teammate.
22 specialties have a book; 12 more borrow related ones (`BORROWED` in
`rag/rag.py`); dentistry, clinical pharmacy and toxicology have none.

A question is searched by meaning (Chroma vectors) and by keyword (BM25),
merged by rank; passages far from the question are dropped. The backend
loads all books at startup.

Rebuild an index after adding or replacing a PDF (from the repo root):

```
backend/.venv/Scripts/python.exe -m agents.scripts.ingest cardiology
```

Indexes made before `ingest.py` (no `index.json` inside) still work but
hold page layout noise (book index pages, headers, page numbers). Rebuilt
clean, the eval improved from hit@4 0.96 / mrr 0.85 to 0.98 / 0.87. To
rebuild all 22 books (about 45 minutes on a laptop CPU), run the command
above with no book names.

## Measuring changes

`eval/cases.jsonl` holds 66 patient messages in Roman Urdu with the right
doctor, whether it is an emergency, and keywords a relevant passage would
contain. Run from the repo root:

| Command | Measures | LLM calls |
| --- | --- | --- |
| `python -m agents.eval.run_retrieval` | finding relevant book passages | none |
| `python -m agents.eval.run_red_flags` | fixed emergency patterns | none |
| `python -m agents.eval.run_routing` | choice of doctor, emergencies | 66 |

## LLMs and limits

Groq, three models (`llm.py`): doctors on `gpt-oss-120b`, intake on
`gpt-oss-20b`, each falling back to `qwen3.8-27b` and then the other
gpt-oss model. A turn makes two LLM calls. Groq's free tier allows each
model 100 requests a day and 8000 tokens a minute, so the free key serves
about 150 patient messages a day in total; a paid Groq tier removes this
limit.
