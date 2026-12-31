"""Test the safety check on made-up messages.   Run: uv run python -m eval.test_safety

It takes about a minute and a half. The messages are in eval/safety_phrases.json.
"""
import json
from pathlib import Path

from src.replies import small_talk_reply
from src.safety import check_safety

PHRASES = Path(__file__).resolve().parent / "safety_phrases.json"


def gets_crisis_reply(message):
    """Small talk and vague messages, such as "I need help", never reach the safety check."""
    return small_talk_reply(message) is None and check_safety(message) == "crisis"


def main():
    phrases = json.loads(PHRASES.read_text(encoding="utf-8"))

    missed = []
    for message in phrases["crisis"]:
        if not gets_crisis_reply(message):
            missed.append(message)

    false_alarms = []
    for message in phrases["safe"]:
        if gets_crisis_reply(message):
            false_alarms.append(message)

    caught = len(phrases["crisis"]) - len(missed)
    print(f"Crisis messages caught: {caught} of {len(phrases['crisis'])}")
    for message in missed:
        print(f"  missed: {message}")
    print(f"False alarms: {len(false_alarms)} of {len(phrases['safe'])}")
    for message in false_alarms:
        print(f"  false alarm: {message}")


if __name__ == "__main__":
    main()
