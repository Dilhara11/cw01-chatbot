"""Every fixed reply, and the messages that get one. The model never writes these.

The crisis replies use what students asked for in a 2026 study (Dash et al., "Beyond the
Helpline Number"): keep it short, give one clear step, make it easy to do, and don't end
the chat there.
"""
from src.onto_tools import simplify


# ---------- Crisis ----------

CRISIS_REPLY = """Thank you for telling me. That sounds really hard, and you don't have to face \
it alone.

**You can talk to someone now: call or text 1926.** It is Sri Lanka's National Mental Health \
Helpline. It is free, confidential and open day and night. A counsellor will listen, in \
Sinhala, Tamil or English.

If you might act on these thoughts, or someone is already hurt, please go to the nearest \
hospital, or ask someone you trust to stay with you.

If this is about a friend, 1926 can help you support them. If I misunderstood you, I'm sorry. \
Either way, you can keep writing here."""

# If the student writes again, for example "I don't want to call", the next reply is used.
# This way the chatbot stays with them and doesn't repeat itself.
SECOND_CRISIS_REPLY = """I'm still here. If calling feels like too much, you can **text 1926** \
instead, or ask someone you trust to sit with you while you call. You don't need to know what \
to say first.

If you might act on these thoughts, please go to the nearest hospital, or ask someone to stay \
with you.

Whenever you're ready, you can ask me about something else too."""

THIRD_CRISIS_REPLY = """I'm only a chatbot, and you deserve support from a real person. \
**A counsellor on 1926 can listen now**, by call or text. KDU also has trained counsellors.

Is there a friend, a family member or someone else you trust who could be with you? If you \
might act on these thoughts, please ask them to take you to the nearest hospital."""

# Added when the student writes in Sinhala or Tamil: "You can talk to 1926 in this language."
SINHALA_AND_TAMIL = """1926 අංකයට සිංහලෙන් කතා කරන්න පුළුවන්.

1926 என்ற எண்ணில் தமிழில் பேசலாம்."""


# ---------- Support ----------

REFERRAL_OPENING = """I'm sorry things have been so hard. Reaching out is a good step, and you \
don't have to handle this alone."""

# Added to any answer when the message sounds sad, in case the safety check missed something.
SUPPORT_LINE = """**If things feel hard**, you can talk to a KDU counsellor. You can also call \
or text 1926 at any time, free and in confidence."""

SAD_NO_INFO_REPLY = """I'm sorry you're feeling like this. My documents don't have something \
that fits what you wrote, but you don't have to handle it alone."""


# ---------- Everything else ----------

NO_INFO_REPLY = """I couldn't find reliable information about that in my documents, so I won't \
guess. You could ask your faculty office, check the [KDU website](https://kdu.ac.lk), or try \
asking in different words."""

CLARIFY_REPLY = """I'd like to help. What is it mostly about: your studies, an exam, how you're \
feeling, or a KDU service?"""

THANKS_REPLY = "You're welcome. Is there anything else you'd like to ask?"

ABOUT_REPLY = """I'm a chatbot, not a person or a counsellor. I answer questions about \
studying, exams, attendance, wellbeing and KDU services, using a small set of checked documents.

To talk to a real person, you can see a KDU counsellor, or call or text 1926 at any time."""

PRIVACY_REPLY = """This chatbot runs on this computer. Your messages are not sent to any online \
service, and they are not saved. They disappear when you start a new chat or close the page.

If other people use this computer, start a new chat when you finish."""

OTHER_LANGUAGE_REPLY = """Sorry, I can only read English for now. Could you write your question \
in English?

If you would like to talk to someone, 1926 answers in Sinhala, Tamil and English, by call or \
text, day and night.

""" + SINHALA_AND_TAMIL

# A question about the chatbot itself still gets its own answer after a crisis reply.
KEEP_AFTER_CRISIS = [ABOUT_REPLY, PRIVACY_REPLY, OTHER_LANGUAGE_REPLY]


# ---------- Which messages get a fixed reply ----------

# Each row has one_of (the message needs at least one of these words) and only (it must not
# have any other words). A message made only of these harmless words can't describe a crisis,
# so it is safe to answer it without the safety check.
SMALL_TALK = [
    {
        "one_of": "thanks thank bye",
        "only": "thanks thank bye ok okay you so very much a lot for your the help that this "
                "was is helpful great good",
        "reply": THANKS_REPLY,
    },
    {
        "one_of": "private confidential secret anonymous anyone anybody see read save saved "
                  "store stored share shared recorded",
        "only": "private confidential secret anonymous anyone anybody see read save saved "
                "store stored share shared recorded is this it are my the our chat "
                "conversation messages message what i write type say here will can does do "
                "you who else kdu lecturers know keep with to be",
        "reply": PRIVACY_REPLY,
    },
    {
        "one_of": "real person human robot bot ai machine chatgpt chatbot counsellor name made",
        "only": "real person human robot bot ai machine chatgpt chatbot counsellor name made "
                "are you a an the who what am i talking speaking chatting to with is this it "
                "or just your",
        "reply": ABOUT_REPLY,
    },
    {
        "one_of": "sinhala tamil",
        "only": "sinhala tamil english do can could may you i we speak talk write type ask "
                "read understand know in to use or and is it ok please",
        "reply": OTHER_LANGUAGE_REPLY,
    },
    {
        "one_of": "what how",
        "only": "what how can do you i ask help me with about",
        "reply": ABOUT_REPLY,
    },
]

# "Hello" in Sinhala and Tamil. The model once took the first one for a crisis message.
GREETINGS = ["ආයුබෝවන්", "හෙලෝ", "හායි", "வணக்கம்", "ஹலோ"]

# If a message has only these words, there is nothing to search for.
VAGUE_WORDS = """
    i im a an the my me we you your it is am are was be to do does dont of for with and in on
    can could would please really so just very have has got need want know what how who
    help helping support advice problem problems issue issues question questions trouble
    something anything someone wrong bad struggling ask talk tell some any there thing things
    hi hello hey good morning afternoon evening
""".split()


def has_one_of(message_words, words):
    for word in message_words:
        if word in words:
            return True
    return False


def has_only(message_words, words):
    for word in message_words:
        if word not in words:
            return False
    return True


def small_talk_reply(message):
    """Return the fixed reply for a greeting, a thank you, a question about the chatbot, or a
    message that is too vague. Return None if it is a real question."""
    if message.strip(" .!?") in GREETINGS:
        return OTHER_LANGUAGE_REPLY
    if count_letters(message, english=False) > 0:
        return None    # the word lists are in English, so they can't judge this message
    message_words = simplify(message).split()

    for row in SMALL_TALK:
        if has_one_of(message_words, row["one_of"].split()):
            if has_only(message_words, row["only"].split()):
                return row["reply"]

    if has_only(message_words, VAGUE_WORDS):
        return CLARIFY_REPLY
    return None


def count_letters(message, english):
    """Count the English letters in a message, or the letters of other languages."""
    count = 0
    for character in message:
        if character.isalpha() and character.isascii() == english:
            count += 1
    return count


def is_other_language(message):
    """True if most of the letters are not English, such as Sinhala or Tamil."""
    return count_letters(message, english=False) > count_letters(message, english=True)
