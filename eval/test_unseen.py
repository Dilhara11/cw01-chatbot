"""Test the ontology and the search on 20 questions that were written after the keywords.

The questions in queries.json were known when the keywords were chosen, so this test is fairer.
It only tests the search, so the language model is not used.

Run: uv run python -m eval.test_unseen
"""
import json
from pathlib import Path

from src.chatbot import best_scores, find_passages
from src.onto_tools import analyse

QUERIES = Path(__file__).resolve().parent / "unseen_queries.json"


def count_found(question, info, relevant_docs):
    """Count how many of the relevant documents are in the top 3."""
    top_3 = list(best_scores(find_passages(question, info)))[:3]
    return len(set(top_3) & set(relevant_docs))


def main():
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    right_concern = 0
    relevant = 0
    found_off = 0
    found_on = 0

    print(f"{'off':>4}{'on':>4}{'of':>4}  question (expected concern -> found concerns)")
    for query in queries:
        question = query["question"]
        info = analyse(question)
        off = count_found(question, None, query["relevant_docs"])
        on = count_found(question, info, query["relevant_docs"])
        total = len(query["relevant_docs"])

        expected = [query["concern"]] if query["concern"] else []
        is_right = set(expected) <= set(info["concerns"]) and (expected or not info["concerns"])
        if is_right:
            right_concern += 1
        relevant += total
        found_off += off
        found_on += on
        mark = "ok  " if is_right else "MISS"
        print(f"{off:>4}{on:>4}{total:>4}  {mark} {question} "
              f"({query['concern']} -> {', '.join(info['concerns']) or 'none'})")

    print(f"\nRight concern: {right_concern} of {len(queries)}")
    print(f"Relevant documents in the top 3, ontology off: {found_off} of {relevant}")
    print(f"Relevant documents in the top 3, ontology on:  {found_on} of {relevant}")


if __name__ == "__main__":
    main()
