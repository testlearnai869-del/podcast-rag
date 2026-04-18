"""One-time setup: index all transcripts into ChromaDB and build the knowledge graph.

Run this once before starting the app:
    python run_indexing.py

Re-running is safe — already-indexed chunks are skipped.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import require_api_key, TRANSCRIPTS_DIR, DATA_DIR
from indexer.loader import load_all_transcripts
from indexer.embedder import build_chroma_index
from indexer.graph import build_knowledge_graph, save_graph

require_api_key()

if not TRANSCRIPTS_DIR.exists():
    print(f"Error: Transcripts directory not found: {TRANSCRIPTS_DIR}")
    print("Set TRANSCRIPTS_DIR in your .env file if it lives somewhere else.")
    sys.exit(1)

DATA_DIR.mkdir(parents=True, exist_ok=True)

print(f"Loading transcripts from {TRANSCRIPTS_DIR} ...")
chunks = load_all_transcripts()
n_episodes = len({c["episode_slug"] for c in chunks})
print(f"  {len(chunks)} chunks from {n_episodes} episodes")

print("\nBuilding vector index (calls OpenAI API) ...")
build_chroma_index(chunks)

print("\nBuilding knowledge graph ...")
graph = build_knowledge_graph(chunks)
save_graph(graph)
print(f"  {len(graph.all_guests)} guests, {len(graph.all_keywords)} topics")

print("\nDone. Run `python run_app.py` to start the search interface.")
