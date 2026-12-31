"""The words, suggested questions and links on the chat page. app.py puts them on the page."""

TITLE = "Student Support Chatbot"
INTRODUCTION = "Hello! Ask me about your studies, exams, wellbeing or KDU services."
INPUT_HINT = "Type your question in English"

# Always visible under the message box.
SAFETY_NOTE = ("AI can make mistakes, so check the sources. "
               "In a crisis, call or text [**1926**](tel:1926), free, day or night.")

# Shown on the first screen, under the suggested questions.
FACTS = [
    (":material/fact_check:", "Answers come from checked documents"),
    (":material/lock:", "Runs on this computer, and nothing is saved"),
    (":material/info:", "Not a counsellor or an official KDU service"),
]

# The sidebar.
HELP_CARD = """## Need to talk to someone?

1926 is free and confidential, day and night, in Sinhala, Tamil and English."""

ABOUT = """**Private.** The chatbot and its AI model run on this computer. Your messages are not \
sent to any online service, and they are not saved. They disappear when you start a new chat or \
close the page.

**Limits.** An AI model writes the answers, so they can be wrong. Check the source before you \
act on a rule. It reads English only.

**Not a counsellor.** This is a student project. It is not professional counselling or an \
official KDU service."""

# When Ollama is not running, or its models are missing.
NOT_RUNNING = """**I can't answer right now, because the AI model on this computer isn't \
ready.** Your question is still here.

If you would like to talk to someone, you can call or text **1926** at any time.

To start the model, run `ollama serve` in a terminal and then press **Try again**. If it is \
already running, download the models with `ollama pull gemma3:4b` and \
`ollama pull nomic-embed-text`."""


# ---------- Suggested questions ----------

# The first screen, and after a reply that could not help.
STARTERS = [
    (":material/calendar_month:", "How do I make a weekly study plan?"),
    (":material/sick:", "What should I do if I fall ill during an exam?"),
    (":material/self_improvement:", "I feel stressed. What can help?"),
    (":material/forum:", "How can I talk to a counsellor at KDU?"),
]

# Shown under an answer. The key is the document that the answer used.
FOLLOW_UPS = {
    "kdu_attendance_rules": ["What if my attendance is below 60%?",
                             "How can I manage my time better?"],
    "kdu_missed_exams": ["Which medical certificates are valid?",
                         "What if I can't go to the Medical Centre?"],
    "kdu_counselling": ["I'm finding it hard to adjust to KDU. What can I do?",
                        "When should I get help for stress?"],
    "kdu_medical": ["Can I see a dentist through KDU?",
                    "What should I do if I fall ill during an exam?"],
    "kdu_library": ["Are there computer labs open at night?",
                    "How do I prepare for a test?"],
    "kdu_career_guidance": ["When is the Career Guidance Unit open?",
                            "Can the Career Guidance Unit help with internships?"],
    "kdu_accommodation_transport": ["Where can I get cheap food at KDU?",
                                    "Which areas do the KDU buses serve?"],
    "helpline_1926": ["How can I talk to a counsellor at KDU?",
                      "When should I get help for stress?"],
    "hilo_homesickness": ["How often should I call home?",
                          "How do I make friends at university?"],
    "nhs_student_stress": ["What are the signs of too much stress?",
                           "When should I get help for stress?"],
    "prospects_manage_stress": ["How much sleep should I get?",
                                "How do I make a weekly study plan?"],
    "union_study_tips": ["What study mistakes should I avoid?",
                         "How do I prepare for a test?"],
    "who_stress": ["How can I sleep better?",
                   "When should I get help for stress?"],
}


# ---------- Links ----------

# The buttons for each service in the ontology: icon, label and link. We have not found an
# official page for the faculty offices or the Medical Centre, so they have no button.
CONTACTS = {
    "NationalHelpline1926": [(":material/call:", "Call 1926", "tel:1926"),
                             (":material/sms:", "Text 1926", "sms:1926")],
    "KDUCounselling": [(":material/open_in_new:", "KDU helpline page",
                        "https://kdu.ac.lk/kdu-helpline/")],
    "CareerGuidanceUnit": [(":material/open_in_new:", "Career Guidance Unit page",
                            "https://units.kdu.ac.lk/career-guidance-unit/")],
}

# An answer that uses one of these documents also gets the buttons of that service.
DOCUMENT_SERVICES = {
    "kdu_counselling": "KDUCounselling",
    "kdu_career_guidance": "CareerGuidanceUnit",
    "helpline_1926": "NationalHelpline1926",
}
