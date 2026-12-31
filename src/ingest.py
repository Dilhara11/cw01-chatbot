"""Turn data/docs/*.txt into a searchable index.   Run: uv run python -m src.ingest

Steps: read each file -> clean it -> split it into chunks -> embed the chunks -> save.
"""
import json
import re
from pathlib import Path

import faiss
import numpy as np
import ollama

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "data" / "docs"
INDEX_DIR = ROOT / "data" / "index"

EMBED_MODEL = "nomic-embed-text"
CHUNK_WORDS = 120
OVERLAP_WORDS = 30


def read_doc(path):
    """Return (header fields, body). One empty line separates the two."""
    head, _, body = path.read_text(encoding="utf-8").partition("\n\n")
    meta = {}
    for line in head.splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, body


def clean(text):
    """Replace line breaks and repeated spaces with single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def chunk(text, size=CHUNK_WORDS, overlap=OVERLAP_WORDS):
    """Split text into pieces of `size` words. Each piece repeats the last
    `overlap` words of the one before, so a fact on a boundary is not cut in half."""
    words = text.split()
    chunks, start = [], 0
    while True:
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            return chunks
        start += size - overlap


def embed(texts, kind):
    """Return one unit-length vector per text. kind is 'document' or 'query',
    because nomic-embed-text was trained with a different prefix for each."""
    result = ollama.embed(model=EMBED_MODEL, input=[f"search_{kind}: {t}" for t in texts])
    vectors = np.array(result["embeddings"], dtype="float32")
    faiss.normalize_L2(vectors)
    return vectors


def main():
    chunks = []
    paths = sorted(DOCS.glob("*.txt"))
    print(f"{'document':<30}{'type':<15}{'words':>6}{'chunks':>8}")
    for path in paths:
        meta, body = read_doc(path)
        text = clean(body)
        pieces = chunk(text)
        for n, piece in enumerate(pieces):
            chunks.append({"chunk_id": f"{path.stem}_{n}", "doc_id": path.stem, "text": piece,
                           "title": meta["Title"], "url": meta["URL"], "type": meta["Type"],
                           "source": meta["Source"], "area": meta["Area"],
                           "applies_to": meta["Applies to"]})
        print(f"{path.stem:<30}{meta['Type']:<15}{len(text.split()):>6}{len(pieces):>8}")

    # The title is embedded with the text so that later chunks keep their topic.
    vectors = embed([f"{c['title']}. {c['text']}" for c in chunks], "document")

    # Inner product of unit-length vectors is cosine similarity.
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    (INDEX_DIR / "chunks.json").write_text(
        json.dumps(chunks, indent=2, ensure_ascii=False), encoding="utf-8")
    faiss.write_index(index, str(INDEX_DIR / "faiss.index"))

    print(f"\n{len(paths)} documents -> {len(chunks)} chunks "
          f"({CHUNK_WORDS} words, {OVERLAP_WORDS} overlap)")
    print(f"Embedded with {EMBED_MODEL}: {index.ntotal} vectors of {index.d} numbers each")
    print("Saved data/index/chunks.json and data/index/faiss.index")


if __name__ == "__main__":
    main()
