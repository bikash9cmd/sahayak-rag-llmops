"""Split markdown documents into chunks for retrieval.

Strategy: one chunk per "## section", prefixed with the document title.
Policy documents are already organised by topic, so a section is a natural
unit of meaning: small enough to be precise, big enough to be self-contained.
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Chunk:
    id: str  # e.g. "deployment-policy#change-windows"
    source: str  # file name, shown as the citation
    title: str  # "Deployment Policy > Change windows"
    text: str


def _slug(text: str) -> str:
    return "-".join(text.lower().split())


def chunk_markdown(name: str, markdown: str) -> list[Chunk]:
    doc_title = name
    chunks: list[Chunk] = []
    section, lines = None, []

    def flush():
        body = "\n".join(lines).strip()
        if section and body:
            title = f"{doc_title} > {section}"
            chunks.append(
                Chunk(
                    id=f"{Path(name).stem}#{_slug(section)}",
                    source=name,
                    title=title,
                    text=f"{title}\n{body}",
                )
            )

    for line in markdown.splitlines():
        if line.startswith("# "):
            doc_title = line[2:].strip()
        elif line.startswith("## "):
            flush()
            section, lines = line[3:].strip(), []
        else:
            lines.append(line)
    flush()
    return chunks


def load_knowledge(folder: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(folder.glob("*.md")):
        chunks.extend(chunk_markdown(path.name, path.read_text()))
    return chunks
