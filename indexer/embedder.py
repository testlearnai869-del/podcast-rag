"""Generate OpenAI embeddings and store them in ChromaDB."""
import time
import chromadb
from openai import OpenAI
from tqdm import tqdm

from config import (
    CHROMA_DIR, OPENAI_API_KEY, EMBEDDING_MODEL, EMBED_BATCH_SIZE
)

_openai = OpenAI(api_key=OPENAI_API_KEY)


_MAX_CHARS = 30000  # ~7500 tokens — safely under the 8192-token API limit


def _truncate(text: str) -> str:
    return text[:_MAX_CHARS] if len(text) > _MAX_CHARS else text


def _embed_batch(texts: list[str]) -> list[list[float]]:
    response = _openai.embeddings.create(
        input=[_truncate(t) for t in texts], model=EMBEDDING_MODEL
    )
    return [item.embedding for item in response.data]


def get_collection() -> chromadb.Collection:
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(
        name="podcast_passages",
        metadata={"hnsw:space": "cosine"},
    )


def build_chroma_index(chunks: list[dict]) -> None:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    collection = get_collection()

    existing_ids = set(collection.get(include=[])["ids"])
    new_chunks = [c for c in chunks if c["id"] not in existing_ids]

    if not new_chunks:
        print("  Index is already up to date.")
        return

    print(f"  Embedding {len(new_chunks)} new chunks ({len(existing_ids)} already indexed)...")

    for start in tqdm(range(0, len(new_chunks), EMBED_BATCH_SIZE)):
        batch = new_chunks[start : start + EMBED_BATCH_SIZE]
        texts = [c["text"] for c in batch]
        embeddings = _embed_batch(texts)

        metadata_keys = ("episode_slug", "guest", "title", "youtube_url", "keywords", "chunk_index")
        collection.add(
            ids=[c["id"] for c in batch],
            embeddings=embeddings,
            documents=texts,
            metadatas=[{k: c[k] for k in metadata_keys} for c in batch],
        )
        time.sleep(0.1)  # gentle rate-limit buffer


def embed_query(question: str) -> list[float]:
    return _embed_batch([question])[0]
