"""Embed the knowledge base and write the vector index shipped with the Lambda.

Runs in CI before packaging, so the index always matches the documents in
the commit being deployed. Usage:

    python scripts/build_index.py [knowledge_dir] [output_path]
"""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from sahayak.bedrock import TitanEmbedder  # noqa: E402
from sahayak.chunking import load_knowledge  # noqa: E402
from sahayak.config import Settings  # noqa: E402


def main() -> None:
    knowledge = Path(sys.argv[1] if len(sys.argv) > 1 else "knowledge")
    output = Path(sys.argv[2] if len(sys.argv) > 2 else "app/sahayak/index.json")
    settings = Settings()
    embedder = TitanEmbedder(settings)

    chunks = load_knowledge(knowledge)
    entries = []
    for chunk in chunks:
        entries.append({**chunk.__dict__, "vector": embedder.embed(chunk.text)})
        print(f"embedded {chunk.id}")

    corpus_hash = hashlib.sha256("".join(c.text for c in chunks).encode()).hexdigest()[:12]
    index = {
        "model": settings.embed_model_id,
        "dimensions": settings.embed_dimensions,
        "corpus_hash": corpus_hash,
        "chunks": entries,
    }
    output.write_text(json.dumps(index))
    print(f"wrote {len(entries)} chunks to {output} (corpus {corpus_hash})")


if __name__ == "__main__":
    main()
