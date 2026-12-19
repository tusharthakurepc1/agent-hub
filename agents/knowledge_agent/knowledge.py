"""Knowledge base: load PDFs into ChromaDB and search them.

Loading: each file gets a signature (SHA-256 of its bytes). Every stored chunk keeps
it, so loading the same file again, even renamed, is skipped.
Searching: Chroma embeds the query with the same model it used for the chunks and
returns the closest ones.

    from agents.knowledge_agent.knowledge import load_document, search
    load_document("document/report.pdf")
    search("internship year", top_n=3)

Load a file from the terminal:
    python -m agents.knowledge_agent.knowledge path/to/file.pdf
"""
import hashlib
from functools import lru_cache
from pathlib import Path

import chromadb
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.tools import tool
from langchain_text_splitters import RecursiveCharacterTextSplitter

from shared.config import REPO_ROOT

COLLECTION_NAME = "documents"
DB_PATH = REPO_ROOT / "chroma_data"
CHUNK_SIZE = 100  # characters per chunk; 500-1000 gives fuller passages (reload files after changing)
CHUNK_OVERLAP = 20
MAX_RESULTS = 20


@lru_cache
def get_collection() -> chromadb.Collection:
    """Open the collection on first use, so importing this module has no side effects."""
    client = chromadb.PersistentClient(path=str(DB_PATH))
    return client.get_or_create_collection(name=COLLECTION_NAME)


# ---------- Loading ----------

def file_signature(file_path: str | Path) -> str:
    """Return the SHA-256 hash of the file's bytes. Same content -> same signature."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):  # 1 MB at a time
            sha256.update(block)
    return sha256.hexdigest()


def load_document(file_path: str | Path) -> int:
    """Store the PDF's chunks. Returns how many were added (0 if already loaded)."""
    file_path = Path(file_path)
    if not file_path.is_file():
        raise FileNotFoundError(f"No file at {file_path}")

    signature = file_signature(file_path)
    collection = get_collection()
    if collection.get(where={"signature": signature}, limit=1)["ids"]:
        print(f"Skipped {file_path.name}: already loaded")
        return 0

    # Step 1: Load PDF (one document per page)
    pages = PyPDFLoader(str(file_path)).load()

    # Step 2: Chunking
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""],
    )
    chunks, metadatas = [], []
    for page in pages:
        for chunk in splitter.split_text(page.page_content):
            chunks.append(chunk)
            metadatas.append({"signature": signature, "source": file_path.name, "page": page.metadata.get("page", 0)})

    if not chunks:
        print(f"Skipped {file_path.name}: no text found")
        return 0

    # Step 3: Store. IDs come from the signature, so they never clash between files.
    collection.add(ids=[f"{signature}-{i}" for i in range(len(chunks))], documents=chunks, metadatas=metadatas)
    print(f"Loaded {file_path.name}: {len(pages)} pages, {len(chunks)} chunks")
    return len(chunks)


# ---------- Searching ----------

def search(query: str, top_n: int = 5) -> list[dict]:
    """Return the top_n chunks closest to the query, best first.

    Each result: {"text", "source", "page" (from 1), "distance" (lower = closer)}.
    """
    query = query.strip()
    collection = get_collection()
    if not query or collection.count() == 0:
        return []

    top_n = max(1, min(int(top_n), MAX_RESULTS))
    results = collection.query(query_texts=[query], n_results=top_n, include=["documents", "metadatas", "distances"])

    return [
        {"text": text, "source": meta.get("source", "unknown"), "page": meta.get("page", 0) + 1, "distance": distance}
        for text, meta, distance in zip(results["documents"][0], results["metadatas"][0], results["distances"][0])
    ]


def format_passages(passages: list[dict]) -> str:
    """Turn search results into numbered text a model can read and cite."""
    if not passages:
        return "No passages found."
    return "\n".join(f"[{i}] ({p['source']}, page {p['page']}) {p['text']}" for i, p in enumerate(passages, start=1))


# ---------- The same functions as tools, for agents that call tools themselves ----------

@tool("load_document")
def load_document_tool(file_path: str) -> int:
    """Load a PDF file into the user's knowledge base. Returns how many chunks were added (0 if already loaded)."""
    return load_document(file_path)


@tool("knowledge_search")
def knowledge_search_tool(query: str, top_n: int = 5) -> str:
    """Search the user's own documents (resume, notes) and return the top_n matching passages. Call it first for every question. If nothing relevant is returned, say it was not found in their documents."""
    passages = search(query, top_n)
    if not passages:
        return "No results: nothing matched, or no documents are loaded."
    return format_passages(passages)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        sys.exit("Usage: python -m agents.knowledge_agent.knowledge path/to/file.pdf [more.pdf ...]")
    for path in sys.argv[1:]:
        load_document(path)
