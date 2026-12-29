FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download the embedding model at build time, not on the first request.
# Needed even with a separate Chroma server: the embeddings are created here, in the client.
RUN python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction as E; E()(['hi'])"

COPY . .

EXPOSE 8000
# One worker only: chat memory lives in the process (InMemorySaver in src/registry.py)
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
