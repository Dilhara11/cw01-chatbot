"""Find the chunks closest in meaning to a question.

Try it: uv run python -m src.retriever "How much attendance do I need?"
"""
import json
import sys
import textwrap
from functools import lru_cache

import faiss

from src.ingest import INDEX_DIR, embed


@lru_cache(maxsize=1)
def load():
    """Read the index and its chunks once, then keep them in memory."""
    index = faiss.read_index(str(INDEX_DIR / "faiss.index"))
    chunks = json.loads((INDEX_DIR / "chunks.json").read_text(encoding="utf-8"))
    return index, chunks


def search(query, k=3):
    """Return the k best chunks, best first. score is cosine similarity (1 = same meaning)."""
    index, chunks = load()
    scores, rows = index.search(embed([query], "query"), min(k, len(chunks)))
    return [{**chunks[row], "score": float(score)} for score, row in zip(scores[0], rows[0])]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How much attendance do I need to sit an exam?"
    print(f"Question: {question}\n")
    for rank, hit in enumerate(search(question), 1):
        print(f"{rank}. score {hit['score']:.3f}  {hit['chunk_id']}  ({hit['type']})")
        print(f"   {hit['title']}")
        print(textwrap.fill(hit["text"], 95, initial_indent="   ", subsequent_indent="   "))
        print()
