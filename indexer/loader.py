"""Parse transcript files and split them into overlapping text chunks."""
import re
from pathlib import Path
from typing import Iterator
import yaml

from config import TRANSCRIPTS_DIR, CHUNK_SIZE_WORDS, CHUNK_OVERLAP_WORDS


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        meta = {}
    return meta, parts[2].strip()


def _extract_transcript_body(body: str) -> str:
    """Strip markdown headers, leaving just the spoken text."""
    lines = []
    for line in body.splitlines():
        if line.startswith("#"):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into overlapping word-count chunks, splitting on paragraph boundaries."""
    paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
    chunks = []
    current: list[str] = []
    current_words = 0

    for para in paragraphs:
        para_words = len(para.split())
        if current_words + para_words > chunk_size and current:
            chunks.append("\n\n".join(current))
            # Overlap: keep trailing paragraphs that sum to ~overlap words
            tail: list[str] = []
            tail_words = 0
            for p in reversed(current):
                pw = len(p.split())
                if tail_words + pw > overlap:
                    break
                tail.insert(0, p)
                tail_words += pw
            current = tail
            current_words = tail_words
        current.append(para)
        current_words += para_words

    if current:
        chunks.append("\n\n".join(current))

    return chunks


def load_all_transcripts() -> list[dict]:
    """Return a flat list of chunk dicts ready for embedding."""
    chunks: list[dict] = []

    transcript_files = sorted(TRANSCRIPTS_DIR.glob("*/transcript.md"))
    if not transcript_files:
        raise FileNotFoundError(f"No transcripts found in {TRANSCRIPTS_DIR}")

    for filepath in transcript_files:
        try:
            text = filepath.read_text(encoding="utf-8")
        except OSError:
            continue

        meta, body = _parse_frontmatter(text)
        body = _extract_transcript_body(body)
        if not body:
            continue

        episode_slug = filepath.parent.name
        keywords = meta.get("keywords") or []
        if isinstance(keywords, str):
            keywords = [k.strip() for k in keywords.split(",")]

        for i, chunk_text in enumerate(_chunk_text(body, CHUNK_SIZE_WORDS, CHUNK_OVERLAP_WORDS)):
            chunks.append({
                "id": f"{episode_slug}__chunk{i:04d}",
                "episode_slug": episode_slug,
                "guest": meta.get("guest", ""),
                "title": meta.get("title", ""),
                "youtube_url": meta.get("youtube_url", ""),
                "keywords": ", ".join(keywords),
                "chunk_index": i,
                "text": chunk_text,
            })

    return chunks
