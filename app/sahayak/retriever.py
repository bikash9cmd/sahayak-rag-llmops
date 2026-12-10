"""In-memory vector search.

The knowledge base is ~40 chunks, so a vector database (OpenSearch, Aurora
pgvector) would cost more per month than the rest of the stack combined.
The index is a JSON file built in CI and shipped inside the Lambda package;
search is a plain cosine similarity over a few dozen vectors (< 1 ms).
Swap point: if the corpus grows to thousands of documents, replace this
class with Bedrock Knowledge Bases or OpenSearch Serverless.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Hit:
    id: str
    source: str
    title: str
    text: str
    score: float


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class Retriever:
    def __init__(self, entries: list[dict]):
        self.entries = entries

    @classmethod
    def from_file(cls, path: Path) -> "Retriever":
        return cls(json.loads(path.read_text())["chunks"])

    def search(self, query_vector: list[float], k: int = 3) -> list[Hit]:
        scored = [
            Hit(e["id"], e["source"], e["title"], e["text"], cosine(query_vector, e["vector"]))
            for e in self.entries
        ]
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:k]
