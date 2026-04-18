"""Build a lightweight knowledge graph mapping guests ↔ topics ↔ episodes."""
import pickle
from dataclasses import dataclass, field
from collections import defaultdict

from config import GRAPH_FILE


@dataclass
class KnowledgeGraph:
    guest_to_episodes: dict[str, list[str]] = field(default_factory=dict)
    episode_to_guest: dict[str, str] = field(default_factory=dict)
    episode_to_keywords: dict[str, list[str]] = field(default_factory=dict)
    keyword_to_episodes: dict[str, list[str]] = field(default_factory=dict)
    all_guests: list[str] = field(default_factory=list)
    all_keywords: list[str] = field(default_factory=list)

    def find_related_episodes(self, query: str) -> list[str]:
        """Return episode slugs that match guest names or keywords in the query."""
        q = query.lower()
        matched: set[str] = set()

        for guest in self.all_guests:
            if guest.lower() in q:
                matched.update(self.guest_to_episodes.get(guest, []))

        for kw in self.all_keywords:
            if kw.lower() in q:
                matched.update(self.keyword_to_episodes.get(kw, []))

        return list(matched)


def build_knowledge_graph(chunks: list[dict]) -> KnowledgeGraph:
    guest_to_episodes: dict[str, set[str]] = defaultdict(set)
    keyword_to_episodes: dict[str, set[str]] = defaultdict(set)
    episode_to_guest: dict[str, str] = {}
    episode_to_keywords: dict[str, list[str]] = defaultdict(list)

    seen_episodes: set[str] = set()
    for chunk in chunks:
        slug = chunk["episode_slug"]
        if slug in seen_episodes:
            continue
        seen_episodes.add(slug)

        guest = chunk["guest"]
        if guest:
            guest_to_episodes[guest].add(slug)
            episode_to_guest[slug] = guest

        raw_kw = chunk.get("keywords", "")
        keywords = [k.strip() for k in raw_kw.split(",") if k.strip()]
        episode_to_keywords[slug] = keywords
        for kw in keywords:
            keyword_to_episodes[kw].add(slug)

    graph = KnowledgeGraph(
        guest_to_episodes={g: list(eps) for g, eps in guest_to_episodes.items()},
        episode_to_guest=episode_to_guest,
        episode_to_keywords=dict(episode_to_keywords),
        keyword_to_episodes={k: list(eps) for k, eps in keyword_to_episodes.items()},
        all_guests=sorted(guest_to_episodes.keys()),
        all_keywords=sorted(keyword_to_episodes.keys()),
    )
    return graph


def save_graph(graph: KnowledgeGraph) -> None:
    GRAPH_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(GRAPH_FILE, "wb") as f:
        pickle.dump(graph, f)


def load_graph() -> KnowledgeGraph:
    if not GRAPH_FILE.exists():
        raise FileNotFoundError("Knowledge graph not found. Run `python run_indexing.py` first.")
    with open(GRAPH_FILE, "rb") as f:
        return pickle.load(f)
