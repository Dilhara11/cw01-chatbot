"""The full chatbot.

Try it: uv run python -m src.chatbot "What attendance do I need to sit an exam?"

answer() at the bottom of this file is the main function. The steps, in order:
  1. Safety check        2. Fixed replies          3. Ontology   4. Retrieval
  5. Prompt              6. Ollama                 7. Answer with sources
"""
import re
import sys

import ollama

from src.ingest import DOCS, read_doc
from src.onto_tools import SERVICES, analyse, find_concerns, simplify
from src.replies import (CRISIS_REPLY, KEEP_AFTER_CRISIS, NO_INFO_REPLY, OTHER_LANGUAGE_REPLY,
                         REFERRAL_OPENING, SAD_NO_INFO_REPLY, SECOND_CRISIS_REPLY,
                         SINHALA_AND_TAMIL, SUPPORT_LINE, THIRD_CRISIS_REPLY, has_one_of,
                         is_other_language, small_talk_reply)
from src.retriever import search
from src.safety import MODEL, check_safety

MIN_SCORE = 0.60          # a chunk with a score below this is not useful
ONTOLOGY_BONUS = 0.10     # added to the score of documents the ontology recommends
PASSAGES = 5              # how many chunks to retrieve
MAX_GAP = 0.08            # ignore chunks that are this far below the best score


# ---------- The prompts ----------

PROMPT = """You help students at KDU, a university in Sri Lanka. You are not a counsellor.

Answer the student's question using ONLY the passages below.
- Use 2 to 4 short sentences in simple, kind English. Speak to the student as "you".
- Stay close to the wording of the passages, and stop when the question is answered.
- For a rule, say the normal rule first. Add an exception only if the passages have one.
- Do not start with "Yes" or "No". Say what the rule or the advice is.
- After each fact, write the label of its passage, like [{example}].
- Do not add any rule, service, number, name or advice that is not in the passages.
- Do not diagnose the student. Do not mention "the passages".
- {missing_rule}
{concern_line}
PASSAGES
{passages}

STUDENT'S QUESTION
{question}
"""

# KDU facts must match the question exactly. General advice only has to be useful for it.
MISSING_RULES = {
    "institutional": "If the passages do not contain the answer, reply only with MISSING.",
    "general": "If the passages have no advice that helps with this question, "
               "reply only with MISSING.",
}

# A wrong KDU fact could cost a student an exam, so KDU documents are checked first. A small model
# answers a short question like this much better than "answer this, but only if you can". Without
# it, a question about the swimming pool got the opening hours of the Career Guidance Unit.
# The two words are not YES and NO, because then the model often answered the student instead:
# "Can I sit the exam with 50% attendance?" got NO, although the documents have the rule.
CHECK_PROMPT = """DOCUMENTS
{documents}
QUESTION
{question}

Is the thing the student asks about actually written in the documents? A document about a \
different topic does not count. Reply with one word: FOUND or MISSING."""

# Sometimes the model says it has no answer in its own words. These phrases show that.
# They are compared with simplified text: small letters, no punctuation.
NO_ANSWER_PHRASES = ["the passages", "not provide information", "not mentioned", "does not mention",
                     "do not mention", "does not cover", "i cannot", "i dont have", "i do not have"]

# Words that point back to something the student said before.
POINTING_WORDS = ["it", "that", "this", "they", "them", "those", "these", "there"]

CRISIS_REPLIES = (CRISIS_REPLY, SECOND_CRISIS_REPLY, THIRD_CRISIS_REPLY)


# ---------- Small helper functions ----------

def is_follow_up(question):
    """True for a message such as "by when?" or "who do I give it to?", which only makes
    sense together with the question before it."""
    words = simplify(question).split()
    if len(words) > 4 and not has_one_of(words, POINTING_WORDS):
        return False

    # "What about transport?" is short too, but the documents can answer it on its own.
    if find_concerns(question):
        return False
    return search(question, k=1)[0]["score"] < MIN_SCORE


def add_earlier_question(question, history):
    """Put the earlier question in front of a follow-up, back to the last complete one."""
    if not history or not is_follow_up(question):
        return question

    earlier = ""
    for message in reversed(history):
        if message["role"] == "user":
            earlier = message["content"] + " " + earlier
            if not is_follow_up(message["content"]):
                break
    return f"Earlier question: {earlier}\nNew question: {question}"


def count_crisis_replies(history):
    """Count the crisis replies at the end of the chat. 0 means the chat is not about a crisis.
    Replies about the chatbot itself, such as the privacy reply, are skipped."""
    count = 0
    for message in reversed(history or []):
        if message["role"] == "assistant" and message["content"] not in KEEP_AFTER_CRISIS:
            if not message["content"].startswith(CRISIS_REPLIES):
                break
            count += 1
    return count


def next_crisis_reply(count):
    """The first reply is used once. After that, the second and the third take turns."""
    if count == 0:
        return CRISIS_REPLY
    if count % 2 == 1:
        return SECOND_CRISIS_REPLY
    return THIRD_CRISIS_REPLY


def split_name(name):
    """Turn a concern name into normal words: "LowAttendance" becomes "Low Attendance"."""
    return re.sub(r"([a-z])([A-Z])", r"\1 \2", name)


def get_score(passage):
    return passage["score"]


def find_passages(question, info):
    """Return the best chunks. info is the ontology result, or None if the ontology is off."""
    query = question
    if info:
        # Add the concern's words to the search.
        for name in info["concerns"]:
            query = query + " " + split_name(name)

    found = search(query, k=100)     # 100 is more than we have, so this returns every chunk

    if info:
        # Move the documents that the ontology recommends up the list.
        for passage in found:
            if passage["doc_id"] in info["resources"]:
                passage["score"] += ONTOLOGY_BONUS
        found.sort(key=get_score, reverse=True)

    # Keep the best chunks, with at most two from the same document.
    best = []
    times_seen = {}
    for passage in found:
        doc_id = passage["doc_id"]
        times_seen[doc_id] = times_seen.get(doc_id, 0) + 1
        if times_seen[doc_id] <= 2 and len(best) < PASSAGES:
            best.append(passage)
    return best


def best_scores(passages):
    """Return each document with its best score, best first."""
    scores = {}
    for passage in passages:
        if passage["doc_id"] not in scores:
            scores[passage["doc_id"]] = round(passage["score"], 2)
    return scores


def make_sources(passages, letter):
    """List each document once, with a label: K1, K2 for KDU and G1, G2 for general."""
    sources = []
    seen = []
    for passage in passages:
        if passage["doc_id"] not in seen:
            seen.append(passage["doc_id"])
            sources.append({
                "label": letter + str(len(seen)),
                "doc_id": passage["doc_id"],
                "title": passage["title"],
                "url": passage["url"],
                "publisher": passage["source"],
                "type": passage["type"],
                "applies_to": passage["applies_to"],
            })
    return sources


def has_answer(question, documents):
    """Ask the model if the documents contain what the student asks about."""
    prompt = CHECK_PROMPT.format(documents=documents, question=question)
    result = ollama.generate(model=MODEL, prompt=prompt,
                             options={"temperature": 0, "seed": 42, "num_predict": 3})
    return "FOUND" in result["response"].upper()


def ask_model(question, sources, info):
    """Ask the local model to answer from these documents. Returns None if it can't."""
    if not sources:
        return None

    # The search uses small chunks, but the model reads the whole document. The documents are
    # short, and this way it never sees an exception without the rule that it belongs to.
    documents = ""
    for source in sources:
        header, text = read_doc(DOCS / f"{source['doc_id']}.txt")
        documents += f"[{source['label']}] {source['title']}: {text.strip()}\n\n"

    document_type = sources[0]["type"]     # the sources are all of the same type
    if document_type == "institutional" and not has_answer(question, documents):
        return None

    concern_line = ""
    if info and info["concerns"]:
        names = ", ".join(split_name(name) for name in info["concerns"])
        concern_line = f"- Background, do not mention it: the question is about {names}.\n"

    prompt = PROMPT.format(
        example=sources[0]["label"],
        missing_rule=MISSING_RULES[document_type],
        concern_line=concern_line,
        passages=documents,
        question=question,
    )
    result = ollama.generate(model=MODEL, prompt=prompt, options={"temperature": 0, "seed": 42})
    text = result["response"].strip()

    if "MISSING" in text:    # in capital letters, because "missing home" is a normal phrase
        return None
    for phrase in NO_ANSWER_PHRASES:
        if phrase in simplify(text):
            return None
    return tidy_labels(text)


def tidy_labels(text):
    """Write the source labels in one style, so that the page can turn each into a link."""
    # [G1 & G2] becomes [G1] [G2].
    for group in re.findall(r"\[[KG]\d[^\]]+\]", text):
        labels = re.findall(r"[KG]\d", group)
        text = text.replace(group, " ".join(f"[{label}]" for label in labels))

    # "within seven days [K1]." becomes "within seven days. [K1]"
    return re.sub(r"((?: ?\[[KG]\d\])+)\.", r".\1", text)


def list_services(info):
    """List the services that the ontology links to this concern, the referral first."""
    names = []
    if info["referral"]:
        names.append(info["referral"])
    for name in info["supported_by"]:
        if name not in names:
            names.append(name)
    return names


def describe_services(names):
    """Write one line for each service, using its title and description in the ontology."""
    lines = []
    for name in names:
        service = SERVICES[name]
        lines.append(f"- **{service['title']}**: {service['description']}")
    return "\n".join(lines)


def make_result(text, kind):
    """Start a result with empty values. The functions below fill in the rest."""
    return {
        "answer": text,
        "kind": kind,            # answer, clarify, no_info, referral or crisis
        "sources": [],           # the documents the answer used
        "concerns": [],          # what the ontology found
        "linked": [],            # the documents the ontology links to those concerns
        "referral": None,        # the service the ontology says is needed
        "services": [],          # every service that can help, the referral first
        "retrieved": [],         # the documents the search found, best first
        "scores": {},            # their scores
        "safety": "ok",          # ok, sad or crisis
        "used_llm": False,
        "model": MODEL,
    }


def make_crisis_result(text, question):
    """Fixed crisis replies always come with 1926 and KDU counselling."""
    result = make_result(text, "crisis")
    if is_other_language(question):
        result["answer"] += "\n\n" + SINHALA_AND_TAMIL
    result["safety"] = "crisis"
    result["concerns"] = ["CrisisRisk"]
    result["referral"] = "NationalHelpline1926"
    result["services"] = ["NationalHelpline1926", "KDUCounselling"]
    return result


def no_update(text):
    """Do nothing. Used when nobody needs the progress messages."""


# ---------- The main functions ----------

def answer(question, use_ontology=True, history=None, on_step=no_update):
    """Answer one question.

    history  the earlier messages, as a list of {"role": ..., "content": ...}
    on_step  a function that is told what is happening, so the page can show progress"""
    fixed_reply = small_talk_reply(question)
    crisis_count = count_crisis_replies(history)
    crisis_reply = next_crisis_reply(crisis_count)

    # 1. Safety check. It runs with the ontology switch on or off. Greetings and other small
    #    talk use only harmless words, so there is nothing to check in them.
    safety = "ok"
    if fixed_reply is None:
        on_step("Reading your message")
        safety = check_safety(question)
    if safety == "crisis":
        return make_crisis_result(crisis_reply, question)

    # 2. Fixed replies. Everything else goes on to steps 3 to 7.
    if fixed_reply is not None:
        result = make_result(fixed_reply, "clarify")
    elif is_other_language(question):
        result = make_result(OTHER_LANGUAGE_REPLY, "clarify")
    else:
        if crisis_count > 0:
            history = None    # never add a crisis message to a search
        result = answer_from_documents(question, use_ontology, history, on_step)
    result["safety"] = safety

    # After a crisis reply, never say "I couldn't find that". Stay with the student.
    if crisis_count > 0 and result["kind"] != "answer":
        if fixed_reply in KEEP_AFTER_CRISIS:
            return make_crisis_result(fixed_reply, question)
        return make_crisis_result(crisis_reply, question)

    if safety == "sad":
        if result["kind"] == "no_info":
            result["answer"] = SAD_NO_INFO_REPLY
        if "1926" not in result["answer"]:
            result["answer"] += "\n\n" + SUPPORT_LINE
    return result


def answer_from_documents(question, use_ontology, history, on_step):
    """Steps 3 to 7: find the right documents and answer from them."""
    question = add_earlier_question(question, history)
    result = make_result(NO_INFO_REPLY, "no_info")

    # 3. Ontology: what is the concern, and what is it linked to?
    info = None
    needs_professional = False
    if use_ontology:
        info = analyse(question)
        needs_professional = info["needs_professional"]
        result["concerns"] = info["concerns"]
        result["linked"] = info["resources"]

    # 4. Retrieval.
    on_step("Searching the documents")
    passages = find_passages(question, info)
    result["scores"] = best_scores(passages)
    result["retrieved"] = list(result["scores"])
    best_score = passages[0]["score"]
    if best_score < MIN_SCORE and not needs_professional:
        return result

    # 5 and 6. Ask the model twice: once with KDU documents, once with general documents.
    # This keeps KDU facts and general advice apart.
    kdu_passages = []
    general_passages = []
    for passage in passages:
        if passage["score"] < MIN_SCORE or passage["score"] < best_score - MAX_GAP:
            continue     # too weak, so the model should not read this document
        if passage["type"] == "institutional":
            kdu_passages.append(passage)
        else:
            general_passages.append(passage)

    on_step("Writing an answer from the documents")
    kdu_sources = make_sources(kdu_passages, "K")
    general_sources = make_sources(general_passages, "G")
    kdu_text = ask_model(question, kdu_sources, info)
    general_text = ask_model(question, general_sources, info)
    result["used_llm"] = True

    if kdu_text is None and general_text is None and not needs_professional:
        return result

    # 7. Put the answer together and keep only the sources it used.
    if info:
        result["referral"] = info["referral"]
        result["services"] = list_services(info)

    parts = []
    if kdu_text:
        parts.append("**KDU information**\n\n" + kdu_text)
    if general_text:
        parts.append("**General guidance**\n\n" + general_text)

    people = []
    if result["services"]:
        people = ["**Who can help**\n\n" + describe_services(result["services"])]
    if needs_professional:
        parts = [REFERRAL_OPENING] + people + parts    # people first, because they matter most
    else:
        parts = parts + people

    result["answer"] = "\n\n".join(parts)
    result["kind"] = "referral" if needs_professional else "answer"
    for source in kdu_sources + general_sources:
        if f"[{source['label']}]" in result["answer"]:
            result["sources"].append(source)
    return result


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What attendance do I need to sit an exam?"
    result = answer(question)
    print(f"Question: {question}\n\n{result['answer']}\n")
    for name in ["kind", "concerns", "referral", "retrieved", "used_llm", "model"]:
        print(f"  {name:<10} {result[name]}")
    for source in result["sources"]:
        print(f"  source     [{source['label']}] {source['title']} ({source['type']})")
