# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A local RAG tool for Lenny's Podcast. Users type a question; the system finds the most relevant passages across ~300 transcripts and generates a cited answer via GPT-4o-mini. Everything runs on the user's laptop — no hosted database, no cloud infrastructure.

## Current index state

- **13,528 chunks** across **303 episodes**, **301 guests**, **94 topics**
- Index lives in `data/chroma_db/`, graph in `data/knowledge_graph.pkl`
- Indexing cost ~$0.14 (OpenAI text-embedding-3-small)

## Setup (one-time)

```bash
cd ~/My-Claude-Projects/podcast-rag
pip install -r requirements.txt
cp .env.example .env       # add OPENAI_API_KEY
python run_indexing.py     # ~5 min, skips already-indexed chunks
python run_app.py          # opens http://localhost:8000
```

## Architecture

```
run_indexing.py          Entry point: load → embed → save graph
run_app.py               Entry point: start FastAPI server + open browser

indexer/
  loader.py              Parse YAML frontmatter + transcript body → overlapping chunks (~400 words)
  embedder.py            OpenAI text-embedding-3-small → ChromaDB (persistent, cosine space)
  graph.py               KnowledgeGraph dataclass: guest↔keyword↔episode mappings (pickle)

search/
  engine.py              ask(question) → hybrid search → GPT-4o-mini → {answer, sources}

web/
  app.py                 FastAPI: GET / serves index.html, POST /api/ask, GET /api/status
  static/                Vanilla HTML/CSS/JS — no build step
```

## How hybrid search works

1. Embed the question with the same model used at index time (`text-embedding-3-small`)
2. ChromaDB cosine query → top 12 passages
3. Graph lookup: if the question mentions a known guest name or keyword, fetch the slugs for those episodes and do a second ChromaDB query restricted to them (top 5)
4. Merge + deduplicate → top 8 passages
5. Prompt GPT-4o-mini with those 8 passages to produce a cited answer

## Key config (`config.py`)

| Variable | Default | Effect |
|---|---|---|
| `TRANSCRIPTS_DIR` | `~/lennys-podcast-transcripts/episodes` | Where transcript `.md` files live |
| `CHUNK_SIZE_WORDS` | 400 | Target words per indexed passage |
| `TOP_K_FINAL` | 8 | Passages sent to GPT-4o-mini |
| `CHAT_MODEL` | `gpt-4o-mini` | Summarization model |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Must stay consistent after indexing |

**Do not change `EMBEDDING_MODEL` after running indexing** — the stored vectors and any new query embeddings must use the same model.

## Transcript format

Files live at `{TRANSCRIPTS_DIR}/{guest-slug}/transcript.md`. Each file has YAML frontmatter (`guest`, `title`, `youtube_url`, `keywords` list) followed by `## Transcript` with speaker-turn paragraphs in the format `Speaker Name (HH:MM:SS):\nText`.

## Re-indexing

`run_indexing.py` is idempotent — skips chunks whose IDs already exist in ChromaDB. To force a full rebuild, delete `data/chroma_db/` and `data/knowledge_graph.pkl`.

## Known issues fixed during setup

- Some transcript chunks exceeded OpenAI's 8192-token limit. `embedder.py` truncates inputs to 30,000 characters (~7,500 tokens) before sending to the API.
