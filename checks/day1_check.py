"""Day 1: knowledge base + retrieval.   Run: uv run python checks/day1_check.py"""
import datetime as dt

from common import (AREAS, CHUNKS, CONTACTS, EVAL, FIELDS, INDEX, TYPES, Checker,
                    check_evidence, find_contacts, load_docs, load_json, verified_contacts)

c = Checker(1)

c.section("Documents")
docs = load_docs()
c.ok(len(docs) >= 12, f"{len(docs)} documents (need 12 or more)", "add .txt files to data/docs")
kdu = [d for d, (m, _) in docs.items() if m.get("Type") == "institutional"]
c.ok(len(kdu) >= 4, f"{len(kdu)} KDU documents (need 4 or more)", "set 'Type: institutional' on KDU files")
areas = {m.get("Area") for m, _ in docs.values()}
c.ok(AREAS <= areas, "all 4 areas are covered", f"missing: {sorted(AREAS - areas)}")

problems = []
for name, (meta, body) in docs.items():
    missing = [f for f in FIELDS if not meta.get(f)]
    if missing:
        problems.append(f"{name}: missing {missing}")
    if meta.get("Type") not in TYPES:
        problems.append(f"{name}: Type must be institutional or general")
    if meta.get("Area") not in AREAS:
        problems.append(f"{name}: Area must be one of {sorted(AREAS)}")
    if not meta.get("URL", "").startswith("http"):
        problems.append(f"{name}: URL must start with http")
    try:
        if dt.date.fromisoformat(meta.get("Accessed", "")) > dt.date.today():
            problems.append(f"{name}: Accessed date is in the future")
    except ValueError:
        problems.append(f"{name}: Accessed must look like 2026-12-28")
    if len(body.split()) < 40:
        problems.append(f"{name}: body has under 40 words")
    if "TODO" in body or "<" in meta.get("Title", ""):
        problems.append(f"{name}: still has template text")
c.ok(docs and not problems, "every document has a full header and body", "; ".join(problems[:6]))

c.section("Contact details")
c.ok(CONTACTS.exists(), "data/verified_contacts.csv exists", "create it from the template")
verified = verified_contacts()
bad = {n: sorted(find_contacts(b) - verified) for n, (_, b) in docs.items()}
bad = {n: v for n, v in bad.items() if v}
c.ok(docs and not bad, "every phone and email in the documents is verified",
     f"verify in the CSV, or remove from the document: {bad}")
c.ok("1926" in verified, "crisis helpline 1926 is verified", "add the 1926 row to the CSV")

c.section("Index")
chunks = load_json(CHUNKS) if CHUNKS.exists() else []
c.ok(chunks, f"chunks.json has {len(chunks)} chunks", "run: uv run python -m src.ingest")
if chunks:
    need = {"chunk_id", "doc_id", "text", "title", "url", "type"}
    c.ok(all(need <= set(x) for x in chunks), "every chunk has its metadata", f"needs {sorted(need)}")
    ids = {x.get("doc_id") for x in chunks}
    c.ok(ids == set(docs), "chunks match the documents exactly",
         f"re-run ingest. Different: {sorted(ids ^ set(docs), key=str)}")
if c.ok(INDEX.exists(), "faiss.index exists", "run: uv run python -m src.ingest"):
    import faiss
    import numpy as np
    index = faiss.deserialize_index(np.frombuffer(INDEX.read_bytes(), dtype="uint8"))
    c.ok(index.ntotal == len(chunks), f"index size {index.ntotal} equals chunk count {len(chunks)}",
         "re-run ingest so both files are saved together")

c.section("Retrieval")
tests = load_json(EVAL / "retrieval_tests.json")
c.ok(len(tests) >= 5 and {t["area"] for t in tests} == AREAS, f"{len(tests)} tests cover all areas")
try:
    from src.retriever import search
except Exception as e:
    c.ok(False, f"src/retriever.py can be imported ({type(e).__name__}: {e})",
         "create search(query, k=3) in src/retriever.py")
else:
    for t in tests:
        try:
            got = [h["doc_id"] for h in search(t["question"], k=3)]
            c.ok(set(got) & set(t["expected_docs"]), f"{t['question']}  ->  {got}",
                 f"expected one of {t['expected_docs']}: improve the document text or chunking")
        except Exception as e:
            c.ok(False, f"{t['question']}  ->  {type(e).__name__}: {e}", "is Ollama running?")

check_evidence(c, ["E3", "E4"])
c.finish()
