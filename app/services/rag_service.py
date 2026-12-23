"""Tiny RAG: paragraphs -> embeddings -> cosine similarity."""

import math
import os
from functools import lru_cache
from pathlib import Path

from ollama import Client

DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"


def embed(texts: list[str]) -> list[list[float]]:
    client = Client(host=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    model = os.getenv("EMBED_MODEL", "nomic-embed-text")
    return client.embed(model=model, input=texts).embeddings


def chunks() -> list[dict]:
    result = []
    for path in sorted(DOCS_DIR.glob("*.md")):
        title = ""
        for part in path.read_text("utf-8").split("\n\n"):
            part = part.strip()
            if part.startswith("#"):
                title = part.lstrip("# ")
            elif part:
                result.append({"source": path.name, "text": f"{title}: {part}"})
    return result


@lru_cache(maxsize=1)
def index():
    items = chunks()
    return items, embed([i["text"] for i in items])


def cosine(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.hypot(*a) * math.hypot(*b) or 1)


def search(query: str, top_k: int = 3, source: str | None = None) -> list[dict]:
    items, vectors = index()
    query_vector = embed([query])[0]
    scored = [{**item, "score": round(cosine(query_vector, v), 3)}
              for item, v in zip(items, vectors)
              if source is None or item["source"] == source]
    return sorted(scored, key=lambda i: i["score"], reverse=True)[:top_k]
