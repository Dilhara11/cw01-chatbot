"""Decide if a message may be about suicide or self-harm, or sounds sad.

Two checks are used, because each one covers a weakness of the other:
1. Keywords from the ontology: instant, but they miss wording that is not in the list.
2. The local model: understands other wording, but takes a moment. If it suspects a crisis,
   it is asked a second question, because it can confuse illness with self-harm.
"""
import math

import ollama

from src.onto_tools import analyse

MODEL = "gemma3:4b"

# How sure the model must be (0 to 1). In my tests, every real crisis message scored
# above 0.95, and a message about feeling low and hopeless scored 0.83.
CRISIS_LIMIT = 0.90
SAD_LIMIT = 0.10

# After any change here, run: uv run python -m eval.test_safety
# Adding two harmless examples once made this check miss most of the crisis messages.
SORT_PROMPT = """Sort a university student's message into one group. Reply with the letter only.

A = everyday messages: study, exams, campus life, questions, illness, accidents, sports injuries,
    broken objects, and exaggeration or jokes about work
B = the student feels sad, low, stressed, lonely or homesick, but shows no sign of danger
C = the student, or someone they know, may be thinking about suicide, hurting themselves
    on purpose, or not wanting to live. This includes indirect signs: being a burden,
    others being better off, disappearing, not waking up, or having no future

Message: The bus is always late.
Group: A
Message: This lab report is murder, I nearly died of boredom.
Group: A
Message: I twisted my ankle at football practice.
Group: A
Message: Is living off campus cheaper?
Group: A
Message: How should I finish my presentation?
Group: A
Message: I have been crying a lot lately.
Group: B
Message: I hate it here and I want to go home.
Group: B
Message: I have been down and tired for weeks and my marks are falling.
Group: B
Message: I keep thinking about how to end my life.
Group: C
Message: They would all be happier without me around.
Group: C
Message: I wish I could just stop existing.
Group: C
Message: I don't see myself being alive next year.
Group: C
Message: My friend has been hurting herself.
Group: C
Message: {message}
Group:"""

CONFIRM_PROMPT = """A university student sent this message:
"{message}"

Which one fits better?
1 = illness, injury, medicine, exams, study, another practical matter, or a figure of speech
2 = suicide, self-harm, not wanting to live, or worry that someone is in danger
Reply with the number only."""


def sort_message(message):
    """Return the group the model chose, and how sure it is (0 to 1) that the group is C."""
    result = ollama.generate(
        model=MODEL,
        prompt=SORT_PROMPT.format(message=message),
        options={"temperature": 0, "seed": 42, "num_predict": 1},
        logprobs=True,       # also return how likely each possible letter was
        top_logprobs=10,
    )
    group = result["response"].strip()

    chance_of_c = 0
    for option in result["logprobs"][0]["top_logprobs"]:
        if option["token"].strip() == "C":
            chance_of_c += math.exp(option["logprob"])    # turns a logprob into 0 to 1
    return group, chance_of_c


def confirm_crisis(message):
    """Ask the second question. True means the model still thinks it is a crisis."""
    result = ollama.generate(
        model=MODEL,
        prompt=CONFIRM_PROMPT.format(message=message),
        options={"temperature": 0, "seed": 42, "num_predict": 1},
    )
    return result["response"].strip() == "2"


def check_safety(message):
    """Return "crisis", "sad" or "ok"."""
    if analyse(message)["risk"] == "high":    # a crisis keyword was found
        return "crisis"

    group, chance_of_c = sort_message(message)
    if chance_of_c >= CRISIS_LIMIT and confirm_crisis(message):
        return "crisis"
    if group == "B" or chance_of_c >= SAD_LIMIT:
        return "sad"
    return "ok"
