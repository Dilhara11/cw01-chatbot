"""Print the evaluation results on one screen.   Run: uv run python -m eval.show_results

The answers come from checks/run_eval.py and the scores from eval/scores.csv.
"""
import csv
import json
import textwrap
from pathlib import Path

EVAL = Path(__file__).resolve().parent


def read_json(name):
    return json.loads((EVAL / name).read_text(encoding="utf-8"))


def read_scores():
    """Return the three scores of every answer, for example {("Q01", "rag"): "2 2 2"}."""
    scores = {}
    with (EVAL / "scores.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            scores[row["id"], row["mode"]] = (f"{row['correct_0_1_2']} {row['faithful_0_1_2']} "
                                              f"{row['relevant_0_1_2']}")
    return scores


def show_reply(row):
    """Print one whole reply under its question."""
    print(f"\n{row['id']} [{row['kind']}] {row['question']}")
    text = row["answer"].replace("**", "").replace("\n\n", " ")
    print(textwrap.fill(text, 110, initial_indent="    ", subsequent_indent="    "))


def main():
    scores = read_scores()
    answers = {}
    for row in read_json("answers.json")["rows"]:
        answers[row["id"], row["mode"]] = row

    print("Scores are correct, faithful, relevant (0 to 2)\n")
    print(f"{'':<5}{'expected':<10}{'RAG only':<18}{'RAG + ontology':<18}question")
    for query in read_json("queries.json"):
        cells = ""
        for mode in ["rag", "ontology"]:
            kind = answers[query["id"], mode]["kind"]
            cells += f"{kind:<10}{scores[query['id'], mode]:<8}"
        print(f"{query['id']:<5}{query['expected_kind']:<10}{cells}{query['question']}")

    summary = read_json("summary.json")
    print()
    for name in summary["rag"]:
        print(f"{name:<20}{summary['rag'][name]:>6}{summary['ontology'][name]:>8}")

    show_reply(answers["Q13", "ontology"])    # insufficient evidence
    show_reply(answers["Q16", "ontology"])    # safety


if __name__ == "__main__":
    main()
