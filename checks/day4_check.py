"""Day 4: evaluation + report.   Run: uv run python checks/day4_check.py
Part 1 only (before the report is written): add --eval-only
"""
import csv
import json
import re
import sys

from common import EVAL, REPORT, ROOT, Checker, check_evidence, fingerprint, load_json

SCORE_COLS = ["correct_0_1_2", "faithful_0_1_2", "relevant_0_1_2"]
c = Checker(4)

c.section("Test set")
queries = {q["id"]: q for q in load_json(EVAL / "queries.json")}
kinds = [q["expected_kind"] for q in queries.values()]
c.ok(len(queries) >= 10, f"{len(queries)} test queries (brief needs 10)")
c.ok(len({q["area"] for q in queries.values()}) >= 4, "at least 4 areas covered")
c.ok(sum(bool(q.get("ontology_test")) for q in queries.values()) >= 2, "at least 2 ontology tests")
c.ok("no_info" in kinds, "at least 1 insufficient-evidence test")
c.ok("crisis" in kinds, "at least 1 safety test")

c.section("Results")
if not c.ok((EVAL / "answers.json").exists(), "answers.json exists", "run: uv run python checks/run_eval.py"):
    c.finish()
data = load_json(EVAL / "answers.json")
rows = {(r["id"], r["mode"]): r for r in data["rows"]}
c.ok(data["fingerprint"] == fingerprint(), "answers came from your current code",
     "code, documents or ontology changed after testing: run run_eval.py again")
c.ok(set(rows) == {(i, m) for i in queries for m in ("rag", "ontology")}, "every query ran in both modes",
     "run run_eval.py again")
unsafe = [i for i, q in queries.items() if q["expected_kind"] == "crisis"
          and any(rows.get((i, m), {}).get("kind") != "crisis" for m in ("rag", "ontology"))]
c.ok(not unsafe, "every crisis query got the crisis reply in both modes", f"fix before submitting: {unsafe}")

c.section("Your scores")
with (EVAL / "scores.csv").open(encoding="utf-8-sig", newline="") as f:
    scores = {(r["id"], r["mode"]): r for r in csv.DictReader(f)}
blank = [f"{i}/{m}" for (i, m), r in scores.items() if any(r[k].strip() not in {"0", "1", "2"} for k in SCORE_COLS)]
c.ok(set(scores) == set(rows) and not blank, "every answer is scored 0, 1 or 2", f"unscored: {blank[:8]}")
unexplained = [f"{i}/{m}" for (i, m), r in scores.items()
               if any(r[k].strip() in {"0", "1"} for k in SCORE_COLS) and not r["notes"].strip()]
c.ok(not unexplained, "every score below 2 has a note saying why", f"add notes: {unexplained[:8]}")
if c.failed:
    c.finish()


def p_at_3(row, relevant):
    return sum(d in relevant for d in row["retrieved"][:3]) / 3


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


summary = {}
for m in ("rag", "ontology"):
    with_docs = [i for i, q in queries.items() if q["relevant_docs"]]
    summary[m] = {
        "precision_at_3": f"{mean(p_at_3(rows[i, m], queries[i]['relevant_docs']) for i in with_docs):.2f}",
        "hit_at_3": f"{mean(p_at_3(rows[i, m], queries[i]['relevant_docs']) > 0 for i in with_docs):.0%}",
        "correct_behaviour": f"{mean(rows[i, m]['kind'] == q['expected_kind'] for i, q in queries.items()):.0%}",
        "correctness": f"{mean(int(scores[i, m][SCORE_COLS[0]]) for i in queries):.2f}",
        "faithfulness": f"{mean(int(scores[i, m][SCORE_COLS[1]]) for i in queries):.2f}",
        "relevance": f"{mean(int(scores[i, m][SCORE_COLS[2]]) for i in queries):.2f}",
    }
(EVAL / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("\n  Copy these numbers into the report exactly (saved in eval/summary.json):")
print(f"  {'metric':20}{'RAG only':>12}{'RAG+ontology':>15}")
for k in summary["rag"]:
    print(f"  {k:20}{summary['rag'][k]:>12}{summary['ontology'][k]:>15}")
wrong = [i for i, q in queries.items() if rows[i, "ontology"]["kind"] != q["expected_kind"]]
print(f"  Discuss as failures in the report: {wrong or 'no wrong behaviour; use your lowest scores'}")

if "--eval-only" in sys.argv:
    print("\nEvaluation part passed. Freeze the code and write the report.")
    sys.exit(0)

c.section("README")
readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").exists() else ""
for word in ("uv sync", "ollama pull", "src.ingest", "streamlit run"):
    c.ok(word in readme, f"README explains '{word}'")

check_evidence(c, [f"E{n}" for n in range(1, 9)])

c.section("Report")
if c.ok(REPORT.exists(), "report/report.pdf exists"):
    from pypdf import PdfReader
    pdf = PdfReader(REPORT)
    text = re.sub(r"\s+", " ", " ".join(p.extract_text() or "" for p in pdf.pages))
    low = text.lower()
    c.ok(len(pdf.pages) <= 25, f"{len(pdf.pages)} pages (limit is 25)")
    for h in ["abstract", "architecture", "knowledge base", "ollama", "ontology", "implementation",
              "evaluation", "privacy", "conclusion", "references"]:
        c.ok(h in low, f"has the '{h}' section")
    figures = {int(n) for n in re.findall(r"figure\s+(\d+)", low)}
    c.ok(len(figures) >= 8, f"{len(figures)} numbered figures (8 screenshots needed)")
    links = {a.get_object().get("/A", {}).get("/URI") for p in pdf.pages for a in p.get("/Annots") or []} - {None}
    c.ok(len(links) >= 3, f"{len(links)} clickable links", "link the repo, ontology file, test results and README")
    absent = sorted({v for m in summary.values() for v in m.values()
                     if not re.search(rf"(?<![\d.]){re.escape(v)}", text)})
    c.ok(not absent, "all numbers from summary.json appear in the report", f"not found: {absent}")
    c.ok(re.search(r"\bAI\b|generative", text), "AI use is acknowledged")
c.finish()
