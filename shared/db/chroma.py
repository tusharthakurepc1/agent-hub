"""Chroma client. Use get_chroma_client() wherever the database is needed.

.env (required):
    CHROMA_URL=http://localhost:8001  # the Chroma server

Run a server on the local data:
    chroma run --path chroma_data --port 8001
"""
import os
from functools import lru_cache
from urllib.parse import urlsplit

import chromadb
from chromadb.api import ClientAPI

import shared.config  # noqa: F401  loads the root .env


@lru_cache(maxsize=1)
def get_chroma_client() -> ClientAPI:
    """Get or create the Chroma client. Raises ValueError if CHROMA_URL is missing or invalid."""
    url = os.getenv("CHROMA_URL", "").strip()
    if not url:
        raise ValueError("CHROMA_URL is not set. Add it to .env, e.g. CHROMA_URL=http://localhost:8001")

    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"CHROMA_URL {url!r} must look like 'http://localhost:8001'")
    ssl = parts.scheme == "https"
    return chromadb.HttpClient(host=parts.hostname, port=parts.port or (443 if ssl else 80), ssl=ssl)
