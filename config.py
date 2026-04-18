from pathlib import Path
from dotenv import load_dotenv
import os
import sys

load_dotenv()

TRANSCRIPTS_DIR = Path(
    os.getenv("TRANSCRIPTS_DIR", "~/lennys-podcast-transcripts/episodes")
).expanduser()

DATA_DIR = Path(__file__).parent / "data"
CHROMA_DIR = DATA_DIR / "chroma_db"
GRAPH_FILE = DATA_DIR / "knowledge_graph.pkl"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
EMBEDDING_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o-mini"

CHUNK_SIZE_WORDS = 400
CHUNK_OVERLAP_WORDS = 60
TOP_K_VECTOR = 12
TOP_K_GRAPH_BOOST = 5
TOP_K_FINAL = 8
EMBED_BATCH_SIZE = 100


def require_api_key():
    if not OPENAI_API_KEY:
        print("Error: OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.")
        sys.exit(1)
