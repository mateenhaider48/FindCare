from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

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


class NoDataRetriever:
    """Stands in for a specialty whose knowledge base is not in the repo yet.

    The agent still works: it gets one note telling it there is no reference
    text, instead of crashing on a missing retriever.
    """

    def __init__(self, name: str):
        self.name = name

    def invoke(self, _query):
        return [Document(page_content=NO_REFERENCE_NOTE)]


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else AGENTS_DIR / p


def build_retriever(pdf_path: str, chroma_db_path: str):
    pdf = _resolve(pdf_path)
    persist_directory = _resolve(chroma_db_path)

    if persist_directory.exists() and any(persist_directory.iterdir()):
        # Existing Chroma DB use karo
        vector_store = Chroma(
            persist_directory=str(persist_directory),
            embedding_function=embeddings,
        )

    elif not pdf.exists():
        print(
            f"[rag] No knowledge base for {persist_directory.parent.name}: "
            "agent will answer without reference text"
        )
        return NoDataRetriever(persist_directory.parent.name)

    else:
        # Sirf jab DB available nahi, tab PDF index karo
        document = PyPDFLoader(str(pdf)).load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
        )
        chunks = splitter.split_documents(document)

        vector_store = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            persist_directory=str(persist_directory),
        )

    return vector_store.as_retriever(search_kwargs={"k": 4})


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
