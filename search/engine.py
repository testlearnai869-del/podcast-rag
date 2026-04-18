"""Hybrid search: vector similarity + graph-based episode boosting → GPT-4o-mini answer."""
from openai import OpenAI

from config import (
    OPENAI_API_KEY, CHAT_MODEL, TOP_K_VECTOR, TOP_K_GRAPH_BOOST, TOP_K_FINAL
)
from indexer.embedder import get_collection, embed_query
from indexer.graph import load_graph, KnowledgeGraph

_openai = OpenAI(api_key=OPENAI_API_KEY)

_ANSWER_PROMPT = """\
You are a research assistant helping product managers learn from Lenny's Podcast.
Answer the question using ONLY the passages below. Be specific and cite guest names.
If the passages don't contain enough information, say so honestly.

Question: {question}

Passages:
{passages}

Write a clear, structured answer (2-4 paragraphs). \
Attribute insights to specific guests. End with a "Sources" list showing Guest — Episode Title."""


def _parse_results(results: dict) -> list[dict]:
    passages = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    for doc, meta, dist in zip(docs, metas, distances):
        passages.append({
            "text": doc,
            "guest": meta.get("guest", ""),
            "title": meta.get("title", ""),
            "youtube_url": meta.get("youtube_url", ""),
            "episode_slug": meta.get("episode_slug", ""),
            "score": round(1 - dist, 4),
        })
    return passages


def _merge_passages(primary: list[dict], secondary: list[dict]) -> list[dict]:
    seen_ids = {p["episode_slug"] + p["text"][:50] for p in primary}
    merged = list(primary)
    for p in secondary:
        key = p["episode_slug"] + p["text"][:50]
        if key not in seen_ids:
            merged.append(p)
            seen_ids.add(key)
    return merged


def _format_passages_for_prompt(passages: list[dict]) -> str:
    parts = []
    for i, p in enumerate(passages, 1):
        parts.append(
            f"[{i}] {p['guest']} — {p['title']}\n{p['text']}"
        )
    return "\n\n---\n\n".join(parts)


def ask(question: str) -> dict:
    collection = get_collection()

    if collection.count() == 0:
        return {
            "answer": "The index is empty. Please run `python run_indexing.py` first.",
            "sources": [],
        }

    query_embedding = embed_query(question)

    # Primary vector search
    primary_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K_VECTOR,
        include=["documents", "metadatas", "distances"],
    )
    passages = _parse_results(primary_results)

    # Graph-based expansion: find episodes related to entities in the query
    try:
        graph: KnowledgeGraph = load_graph()
        related_slugs = graph.find_related_episodes(question)
        if related_slugs:
            boost_results = collection.query(
                query_embeddings=[query_embedding],
                n_results=TOP_K_GRAPH_BOOST,
                where={"episode_slug": {"$in": related_slugs[:20]}},
                include=["documents", "metadatas", "distances"],
            )
            boost_passages = _parse_results(boost_results)
            passages = _merge_passages(passages, boost_passages)
    except FileNotFoundError:
        pass  # graph not available; pure vector search is fine

    passages = passages[:TOP_K_FINAL]

    prompt = _ANSWER_PROMPT.format(
        question=question,
        passages=_format_passages_for_prompt(passages),
    )

    response = _openai.chat.completions.create(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=1200,
    )
    answer = response.choices[0].message.content.strip()

    sources = [
        {
            "guest": p["guest"],
            "title": p["title"],
            "youtube_url": p["youtube_url"],
            "text": p["text"],
            "score": p["score"],
        }
        for p in passages
    ]

    return {"answer": answer, "sources": sources}


def get_index_stats() -> dict:
    try:
        collection = get_collection()
        count = collection.count()
    except Exception:
        count = 0

    try:
        graph = load_graph()
        n_guests = len(graph.all_guests)
        n_keywords = len(graph.all_keywords)
        n_episodes = len(graph.episode_to_guest)
    except FileNotFoundError:
        n_guests = n_keywords = n_episodes = 0

    return {
        "indexed_chunks": count,
        "episodes": n_episodes,
        "guests": n_guests,
        "topics": n_keywords,
        "ready": count > 0,
    }
