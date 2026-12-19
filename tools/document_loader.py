"""Load PDFs into ChromaDB, skipping files that were already loaded.

Each file gets a signature: the SHA-256 hash of its bytes. Every stored chunk
keeps that signature, so loading the same file again (even renamed) is skipped.

    from tools.document_loader import load_document
    load_document("document/report.pdf")
"""
import hashlib
from pathlib import Path

import chromadb
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.tools import tool

from shared.config import REPO_ROOT

COLLECTION_NAME = "documents"

client = chromadb.PersistentClient(path=str(REPO_ROOT / "chroma_data"))
collection = client.get_or_create_collection(name=COLLECTION_NAME)


def file_signature(file_path: str | Path) -> str:
    """Return the SHA-256 hash of the file's bytes. Same content -> same signature."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):  # 1 MB at a time
            sha256.update(block)
    return sha256.hexdigest()

def feed_document(file_path: Path, signature: str) -> int:
    """Load the PDF, split it into chunks, and store them with the file's signature."""
    # Step 1: Load PDF (one document per page)
    pages = PyPDFLoader(str(file_path)).load()

    # Step 2: Chunking
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=100,
        chunk_overlap=20,
        separators=["\n\n", "\n", " ", ""],
    )
    chunks, metadatas = [], []
    for page in pages:
        for chunk in splitter.split_text(page.page_content):
            chunks.append(chunk)
            metadatas.append({
                "signature": signature,
                "source": file_path.name,
                "page": page.metadata.get("page", 0),
            })

    if not chunks:
        print(f"Skipped {file_path.name}: no text found")
        return 0

    # Step 3: Store. IDs come from the signature, so they never clash between files.
    collection.add(
        ids=[f"{signature}-{i}" for i in range(len(chunks))],
        documents=chunks,
        metadatas=metadatas,
    )
    print(f"Loaded {file_path.name}: {len(pages)} pages, {len(chunks)} chunks")
    return len(chunks)


@tool
def load_document(file_path: str | Path) -> int:
    """Store the file's chunks in ChromaDB. Returns how many chunks were added (0 if already loaded)."""
    if file_path is None:
        raise ValueError("file_path is required")
    file_path = Path(file_path)
    if not file_path.is_file():
        raise FileNotFoundError(f"No file at {file_path}")

    # Check for the signature: skip files that are already in the collection.
    signature = file_signature(file_path)
    if collection.get(where={"signature": signature}, limit=1)["ids"]:
        print(f"Skipped {file_path.name}: already loaded")
        return 0

    return feed_document(file_path, signature)