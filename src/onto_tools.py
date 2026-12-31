"""Use the ontology to work out what a question is about.

Try it: uv run python -m src.onto_tools "My attendance has dropped below 80%"
"""
import re
import sys
from pathlib import Path

from owlready2 import get_ontology

OWL_FILE = Path(__file__).resolve().parent.parent / "ontology" / "counselling.owl"


def simplify(text):
    """Make text easy to compare: "I DON'T know!" becomes "i dont know"."""
    text = text.lower()
    text = text.replace("'", "").replace("’", "")
    text = re.sub(r"[^a-z0-9]+", " ", text)    # anything else becomes a space
    return text.strip()


def read_concern(item):
    """Follow the relationships from one concern and collect what they point to."""
    referral = None
    if item.requiresReferral:
        referral = item.requiresReferral[0].name

    return {
        "name": item.name,
        "risk": item.riskLevel,
        "keywords": [simplify(word) for word in item.keyword],
        "resources": [document.docId for document in item.recommendsResource],
        "referral": referral,
    }


def load_concerns():
    """Read every concern from counselling.owl, with the most serious first:
    high risk before low risk, and wellbeing before academic when the risk is the same."""
    with open(OWL_FILE, "rb") as file:
        onto = get_ontology("http://example.org/counselling.owl").load(fileobj=file)

    items = onto.WellbeingConcern.instances() + onto.AcademicConcern.instances()

    concerns = []
    for risk in ["high", "medium", "low"]:
        for item in items:
            if item.riskLevel == risk:
                concerns.append(read_concern(item))
    return concerns


CONCERNS = load_concerns()    # read the file once, when the program starts


def mentions(question, keyword):
    """True if the keyword is in the question as whole words.
    The spaces stop "stress" from matching inside "distressing"."""
    return f" {keyword} " in f" {question} "


def find_concerns(question):
    """Return every concern that has at least one keyword in the question."""
    question = simplify(question)
    found = []
    for concern in CONCERNS:
        for keyword in concern["keywords"]:
            if mentions(question, keyword):
                found.append(concern)
                break    # one keyword is enough, so go to the next concern
    return found


def analyse(question):
    """Return the concerns in a question, with their documents, referral and risk."""
    result = {"concerns": [], "resources": [], "referral": None, "risk": "low"}
    found = find_concerns(question)

    for concern in found:
        result["concerns"].append(concern["name"])
        for doc_id in concern["resources"]:
            if doc_id not in result["resources"]:
                result["resources"].append(doc_id)

        # The most serious concern comes first, so its referral is the one we keep.
        if result["referral"] is None:
            result["referral"] = concern["referral"]

    if found:
        result["risk"] = found[0]["risk"]
    return result


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "My attendance has dropped below 80%"
    print(f"Question: {question}")
    for name, value in analyse(question).items():
        print(f"  {name:<10} {value}")
