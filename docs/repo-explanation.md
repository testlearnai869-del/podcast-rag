# Repo Explainer: podcast-rag

---

## 1. Product Overview
A search tool that lets you ask plain-English questions about Lenny's Podcast and get cited answers drawn from across all 303 episodes. It runs entirely on your own laptop — no internet connection required once set up, except to call OpenAI's text generation service.

## 2. Problem It Solves
Lenny's Podcast has accumulated hundreds of hours of interviews with product managers, founders, and growth experts — but that knowledge is locked inside audio and transcript files that no one can practically search. If you want to know what three different guests said about hiring, or what Shreyas Doshi specifically said about prioritization, your only option is to listen to dozens of episodes or hope someone summarized them. This tool makes the entire archive queryable in seconds, surfacing the most relevant moments from across all 300+ episodes and synthesizing them into a coherent answer.

## 3. Who It's For
Product managers and growth professionals who want to learn from the podcast without spending hundreds of hours listening. Specifically: people who already know the podcast exists and trust its content, but need to extract insights quickly for a specific decision they're facing — like how to structure a roadmap, approach a difficult hire, or think about retention.

## 4. How It Works (Non-Technical)
When you first set it up, the tool reads every transcript and turns each passage into a kind of "fingerprint" that captures its meaning — not just the words, but the idea behind them. It also builds a map of who said what about which topics. Both get saved on your machine. When you ask a question, the tool finds the passages whose meaning is closest to your question, checks whether any guests or topics you mentioned are particularly relevant, and pulls the best matches together. It then hands those passages to an AI model that writes you a clear, attributed answer — like a research assistant who has read everything and can explain it back to you.

## 5. Architecture Overview
The codebase is split into three layers that run in sequence. The `indexer/` layer handles everything that happens once at setup: `loader.py` reads all 303 transcript files, strips markdown formatting, and chops each transcript into overlapping 400-word passages; `embedder.py` converts each passage into a numerical vector (a meaning fingerprint) using OpenAI's embedding API and stores them in a local database called ChromaDB; and `graph.py` builds a lookup structure connecting guest names to episodes and topics to episodes, saved as a pickle file. The `search/` layer handles live queries: `engine.py` embeds the user's question, runs a similarity search against ChromaDB to find the top 12 matching passages, optionally expands those results using the graph if a guest or topic name appears in the question, and sends the final 8 passages to GPT-4o-mini to produce a cited answer. The `web/` layer is a minimal FastAPI server that serves a single-page HTML interface and exposes two API endpoints — one to submit questions, one to check index status.

## 6. Key Technologies
- **Python**: primary language for all backend logic — data processing, API server, and AI integration
- **ChromaDB**: a local vector database that stores passage embeddings and supports fast similarity search without needing a cloud service
- **OpenAI `text-embedding-3-small`**: converts text passages and questions into numerical vectors so that meaning-based (not keyword-based) search is possible
- **OpenAI `gpt-4o-mini`**: reads the retrieved passages and writes a coherent, cited answer to the user's question
- **FastAPI**: lightweight Python web framework that serves the browser interface and handles API requests
- **PyYAML**: parses the YAML frontmatter at the top of each transcript file to extract guest name, episode title, YouTube URL, and topic keywords
- **tqdm**: displays a progress bar during the ~5-minute indexing process so the user knows it hasn't frozen

## 7. Notable Design Decisions
**Idempotent indexing with chunk-level IDs.** Each passage is assigned a stable ID (`{episode-slug}__chunk{n}`). Re-running the indexer skips any ID already in ChromaDB. This means adding new transcripts later won't require re-embedding everything — a practical choice that saves both time and API cost.

**Two-stage hybrid search.** Rather than pure vector search, the engine first retrieves passages by semantic similarity, then does a second targeted query restricted to episodes that match guest names or topic keywords found in the question. This is a lightweight substitute for a full graph traversal and handles the common case ("what did Shreyas say about X") without requiring a heavyweight graph database.

**No framework on the frontend.** The UI is plain HTML, CSS, and JavaScript with no build step, no npm, and no bundler. This keeps the project runnable with a single `python run_app.py` command and eliminates an entire category of dependency problems for non-technical users.

**Truncation instead of splitting for oversized chunks.** When a passage exceeds OpenAI's 8,192-token input limit (which happened with some sponsor reads or long monologues), the embedder truncates the text at 30,000 characters rather than re-splitting it. This is a pragmatic fix — it may slightly degrade embedding quality for a handful of chunks, but it keeps the indexer simple and the truncated content is still semantically meaningful.

## 8. How to Run It
1. Install Python dependencies: `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and add your OpenAI API key (`OPENAI_API_KEY=sk-...`)
3. Run `python run_indexing.py` — this indexes all 303 transcripts and takes roughly 5 minutes on a subsequent run (first run took ~10 minutes)
4. Run `python run_app.py` — your browser opens automatically at `http://localhost:8000`
5. Type any question into the search box and press Ask

*Note: the transcripts are expected at `~/lennys-podcast-transcripts/episodes/`. If yours live elsewhere, set `TRANSCRIPTS_DIR` in your `.env` file.*

## 9. What's Missing or Incomplete
**No test suite.** There are zero automated tests — no unit tests for the chunker or graph builder, no integration tests for the search pipeline. If the transcript format changes or a dependency upgrades with a breaking change, nothing will catch it.

**No re-ranking or quality scoring.** The final 8 passages sent to GPT-4o-mini are selected purely by vector similarity score and graph match — there's no second-pass re-ranker to check whether the passages are actually relevant to the question. Occasionally this will surface tangentially related passages.

**Keyword-only graph matching.** The graph enhancement step matches guest names and topic keywords by simple substring search against the raw question text. It won't catch paraphrases — asking "what do growth leaders say about activation?" won't match the keyword "onboarding" even if they mean the same thing.

**No UI for managing the index.** There's no way to see what's indexed, add new episodes, or remove old ones through the browser — all index management requires running CLI scripts directly.

## 10. One-Line Summary
A local search engine for Lenny's Podcast that lets product managers ask plain-English questions and get cited answers drawn from 303 episodes — running entirely on their own laptop with no subscription or cloud account required.
