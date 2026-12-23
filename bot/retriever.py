"""Retrieval: split the policy files into chunks and rank them with BM25."""
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Plus

from bot.text import keywords

KB_DIR = Path(__file__).parent.parent / "knowledge_base"


@dataclass(frozen=True)
class Chunk:
    source: str  # for example "refunds.md#Refund window"
    text: str


def load_chunks(folder: Path = KB_DIR) -> list[Chunk]:
    chunks = []
    for path in sorted(folder.glob("*.md")):
        for section in path.read_text(encoding="utf-8").split("\n## ")[1:]:
            title, _, body = section.partition("\n")
            chunks.append(Chunk(f"{path.name}#{title.strip()}", body.strip()))
    return chunks


class Retriever:
    def __init__(self, chunks: list[Chunk] | None = None):
        self.chunks = load_chunks() if chunks is None else chunks
        self.words = [keywords(c.source.split("#")[-1] + " " + c.text) for c in self.chunks]
        self.index = BM25Plus(self.words)

    def search(self, question: str, top_k: int = 3) -> list[Chunk]:
        query = keywords(question)
        scores = self.index.get_scores(query)
        ranked = sorted(range(len(self.chunks)), key=lambda i: -scores[i])
        # Keep only chunks that share at least one keyword with the question.
        return [self.chunks[i] for i in ranked[:top_k] if set(query) & set(self.words[i])]
