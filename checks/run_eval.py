"""Day 4: asks every question in eval/queries.json twice (ontology off, then on).

Run: uv run python checks/run_eval.py
Writes eval/answers.json (never edit it) and eval/scores.csv (you fill in the scores).
Safe to stop and restart: it continues where it left off, unless your code has changed.
"""
import csv
import json
import time

from common import EVAL, fingerprint, load_json

from src.chatbot import answer

ANSWERS, SCORES = EVAL / "answers.json", EVAL / "scores.csv"
COLUMNS = ["id", "mode", "question", "kind", "answer", "sources",
           "correct_0_1_2", "faithful_0_1_2", "relevant_0_1_2", "notes"]
HUMAN = COLUMNS[6:]

mark = fingerprint()
old = load_json(ANSWERS) if ANSWERS.exists() else {}
rows = old.get("rows", []) if old.get("fingerprint") == mark else []
done = {(r["id"], r["mode"]) for r in rows}
queries = load_json(EVAL / "queries.json")
jobs = [(q, m) for m in ("rag", "ontology") for q in queries if (q["id"], m) not in done]
print(f"{len(done)} answers already saved, {len(jobs)} to do")

for n, (q, mode) in enumerate(jobs, 1):
    start = time.time()
    r = answer(q["question"], use_ontology=(mode == "ontology"))
    rows.append({"id": q["id"], "mode": mode, "question": q["question"], "kind": r["kind"],
                 "answer": r["answer"], "sources": [s["doc_id"] for s in r["sources"]],
                 "retrieved": list(r["retrieved"])[:3], "concerns": r["concerns"],
                 "referral": r["referral"], "used_llm": r["used_llm"], "model": r["model"],
                 "seconds": round(time.time() - start, 1)})
    ANSWERS.write_text(json.dumps({"fingerprint": mark, "rows": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{n}/{len(jobs)}] {q['id']} {mode:8} {r['kind']:8} {rows[-1]['seconds']}s")

# Keep a score only if that exact answer has not changed.
kept = {}
if SCORES.exists():
    with SCORES.open(encoding="utf-8-sig", newline="") as f:
        kept = {(r["id"], r["mode"], r["answer"]): r for r in csv.DictReader(f)}
with SCORES.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, COLUMNS)
    w.writeheader()
    for r in sorted(rows, key=lambda x: (x["id"], x["mode"])):
        before = kept.get((r["id"], r["mode"], r["answer"]), {})
        w.writerow({**{k: r[k] for k in COLUMNS[:5]}, "sources": "; ".join(r["sources"]),
                    **{k: before.get(k, "") for k in HUMAN}})
print("Done. Now open eval/scores.csv, read each answer, and fill in the four last columns.")
