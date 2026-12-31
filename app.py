"""The chat page.   Run: uv run streamlit run app.py

The words and links are in page_text.py, and the colours are in .streamlit/config.toml.

Streamlit runs this whole file again after every click. The chat is kept in
st.session_state, which is not cleared between runs. The page is put together at the
bottom of this file, so start reading there.
"""
from datetime import date

import ollama
import streamlit as st

from page_text import (ABOUT, CONTACTS, DOCUMENT_SERVICES, FACTS, FOLLOW_UPS, HELP_CARD, INPUT_HINT,
                       INTRODUCTION, NOT_RUNNING, SAFETY_NOTE, STARTERS, TITLE)
from src.chatbot import ONTOLOGY_BONUS, answer, split_name
from src.onto_tools import SERVICES
from src.retriever import load

AVATARS = {"user": ":material/person:", "assistant": ":material/smart_toy:"}

# How the headings in an answer look on the page.
HEADINGS = {
    "**KDU information**": "## :material/account_balance: KDU information",
    "**General guidance**": "## :material/lightbulb: General guidance",
    "**Who can help**": "## :material/group: Who can help",
}

SAFETY_RESULTS = {
    "ok": "no sign of a crisis",
    "sad": "the message sounds sad, so a line about support was added",
    "crisis": "possible crisis, so a fixed reply was used",
}

# The AI model writes every other kind of reply.
FIXED_REPLIES = {
    "clarify": "fixed text, because there was nothing to look up",
    "no_info": "fixed text, because the documents do not have the answer",
    "crisis": "fixed text, because the AI model must never write a crisis reply",
}

# The icon is a local file, because Streamlit downloads a ":material/..." icon from the internet.
# 340 is the width of the sidebar, so that two buttons fit next to each other.
st.set_page_config(page_title=TITLE, page_icon="assets/icon.png", initial_sidebar_state=340)

if "messages" not in st.session_state:
    st.session_state.messages = []


# ---------- What the buttons do ----------

def ask(question):
    """Add a question to the chat. It has no reply yet, so reply() answers it next."""
    st.session_state.messages.append({"role": "user", "content": question})


def start_new_chat():
    st.session_state.messages = []


def chat_as_text():
    """Write the chat as plain text, for the "Save chat" button."""
    lines = [TITLE, f"Saved on {date.today()}", ""]
    for message in st.session_state.messages:
        name = "You" if message["role"] == "user" else "Chatbot"
        lines.append(f"{name}: {message['content']}")
        if "result" in message:
            for source in message["result"]["sources"]:
                lines.append(f"[{source['label']}] {source['title']}: {source['url']}")
        lines.append("")
    return "\n".join(lines)


# ---------- Parts of a reply ----------

def show_reply(result):
    """Show the reply one paragraph at a time. The contact buttons come right after the first
    paragraph about a service, because that is where the student needs them."""
    size = "large" if result["kind"] == "crisis" else "medium"
    services = list_services(result)
    buttons_shown = False

    for paragraph in result["answer"].split("\n\n"):
        st.markdown(decorate(paragraph, result["sources"]), anchors=False)
        about_a_service = "1926" in paragraph or paragraph.startswith("- **")
        if about_a_service and not buttons_shown:
            show_contacts(services, size)
            buttons_shown = True

    if not buttons_shown:
        show_contacts(services, size)
    show_sources(result["sources"])


def decorate(paragraph, sources):
    """Give a heading its icon, and make each [K1] a link to its source."""
    if paragraph in HEADINGS:
        return HEADINGS[paragraph]
    for source in sources:
        label = source["label"]
        link = f"[:{colour(source)}-badge[{label}]]({source['url']})"
        paragraph = paragraph.replace(f"[{label}]", link)
    return paragraph


def list_services(result):
    """The services from the ontology, and any service that a source document is about."""
    services = list(result["services"])
    for source in result["sources"]:
        service = DOCUMENT_SERVICES.get(source["doc_id"])
        if service and service not in services:
            services.append(service)
    return services


def show_contacts(services, size="medium"):
    """Show a button for each service that has a link, such as "Call 1926"."""
    with st.container(horizontal=True):
        for service in services:
            for icon, label, link in CONTACTS.get(service, []):
                kind = "primary" if link == "tel:1926" else "secondary"
                st.link_button(label, link, icon=icon, type=kind, size=size)


def colour(source):
    """KDU sources are green and general sources are blue. Their letters differ too."""
    return "green" if source["type"] == "institutional" else "blue"


def show_sources(sources):
    if not sources:
        return
    lines = ["## :material/link: Sources"]
    for source in sources:
        lines.append(f"- :{colour(source)}-badge[{source['label']}] "
                     f"[{source['title']}]({source['url']})  \n"
                     f"  :small[{source['publisher']}. Applies to: {source['applies_to']}]")
    st.markdown("\n".join(lines), anchors=False)


def show_details(result, used_ontology):
    """Show the steps behind the reply, with the real results of each step."""
    concerns = [split_name(name) for name in result["concerns"]]
    referral = "none"
    if result["referral"]:
        referral = SERVICES[result["referral"]]["title"]
    by_model = f"written by {result['model']}, running on this computer"
    writer = FIXED_REPLIES.get(result["kind"], by_model)

    with st.expander("How this answer was made", icon=":material/account_tree:",
                     expanded=open_details):
        st.markdown(f"1. **Safety check:** {SAFETY_RESULTS[result['safety']]}\n"
                    f"2. **Ontology:** {'on' if used_ontology else 'off'}. "
                    f"Concern: **{', '.join(concerns) or 'none'}**. Referral: {referral}\n"
                    f"3. **Documents found:** {'best match first' if result['scores'] else 'none'}")
        if result["scores"]:
            st.table(document_rows(result), hide_index=True)
        st.markdown(f"4. **Answer:** {writer}")


def document_rows(result):
    """Make one table row for each document that the search found."""
    labels = {source["doc_id"]: source["label"] for source in result["sources"]}
    rows = []
    for doc_id, score in result["scores"].items():
        linked = "no"
        if doc_id in result["linked"]:
            linked = f"yes, +{ONTOLOGY_BONUS:.2f}"
        rows.append({
            "Document": doc_id,
            "Score": f"{score:.2f}",
            "Linked by ontology": linked,
            "Used in answer": labels.get(doc_id, "no"),
        })
    return rows


def show_message(message):
    """Show one message from the student or from the chatbot."""
    with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
        if message["role"] == "user":
            st.text(message["content"])
            return

        result = message["result"]
        show_reply(result)

        # The details would be in the way in a crisis, and small talk has none to show.
        if open_details or result["kind"] in ("answer", "referral", "no_info"):
            show_details(result, message["used_ontology"])


def scroll_to_here(number_of_messages):
    """Move the page so that this spot is at the top of the screen.

    Streamlit has no Python function for this, so it is one line of JavaScript. It waits a
    moment, so that the new message is on the page first. The browser runs it only when this
    text changes, so the page moves for a new message and stays still after other clicks."""
    spot = f"message-{number_of_messages}"
    st.html(f"""<div id="{spot}" style="scroll-margin-top: 4rem"></div>
        <script>
        setTimeout(() => document.getElementById("{spot}")?.scrollIntoView(), 300)
        </script>""", unsafe_allow_javascript=True)


# ---------- Suggested questions ----------

def show_welcome():
    """The first screen: what to ask, and what the student should know."""
    columns = st.columns(2)
    for number, (icon, question) in enumerate(STARTERS):
        columns[number % 2].button(question, icon=icon, on_click=ask, args=(question,),
                                   width="stretch")
    st.space("small")
    st.markdown("  \n".join(f"{icon} {fact}" for icon, fact in FACTS))


def pick_suggestions(result):
    """Choose questions that fit the last reply and were not asked before."""
    if result["kind"] == "crisis":
        return []    # nothing should draw attention away from the help

    if result["sources"]:
        questions = []
        for source in result["sources"]:    # the best source comes first
            questions += FOLLOW_UPS.get(source["doc_id"], [])
        most = 2
    else:
        questions = [question for icon, question in STARTERS]
        most = 4

    asked = [message["content"] for message in st.session_state.messages]
    suggestions = []
    for question in questions:
        if question not in asked and question not in suggestions:
            suggestions.append(question)
    return suggestions[:most]


def show_suggestions(result):
    suggestions = pick_suggestions(result)
    if not suggestions:
        return
    st.markdown(":small[You could also ask:]")
    with st.container(horizontal=True):
        for question in suggestions:
            st.button(question, on_click=ask, args=(question,), size="small")


# ---------- Answering ----------

def reply():
    """Answer the last question, then run the page again to show the reply."""
    history = st.session_state.messages[:-1]
    question = st.session_state.messages[-1]["content"]

    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        try:
            with st.status("Reading your message") as status:
                def show_step(text):
                    status.update(label=text)
                result = answer(question, use_ontology, history, show_step)
        except (ConnectionError, ollama.ResponseError):
            st.warning(NOT_RUNNING)
            st.button("Try again", icon=":material/refresh:", type="primary")
            return

    st.session_state.messages.append({"role": "assistant", "content": result["answer"],
                                      "result": result, "used_ontology": use_ontology})
    st.rerun()


# ---------- Sidebar ----------

def show_documents(kind):
    """List the documents of one type, with links."""
    index, chunks = load()
    lines = []
    for chunk in chunks:
        first_chunk = chunk["chunk_id"].endswith("_0")    # so each document is listed once
        if first_chunk and chunk["type"] == kind:
            lines.append(f"- [{chunk['title']}]({chunk['url']})")
    st.markdown("\n".join(lines))


# The page starts here. The message box is first in the code, although it is at the bottom of the
# screen, so that everything after it already knows about the new question.
with st.bottom:
    new_question = st.chat_input(INPUT_HINT, max_chars=1000, submit_mode="disable")
    st.markdown(f":small[{SAFETY_NOTE}]")    # st.caption is too pale to read easily
if new_question:
    ask(new_question)

with st.sidebar:
    with st.container(border=True):
        st.markdown(HELP_CARD, anchors=False)
        show_contacts(["NationalHelpline1926", "KDUCounselling"])

    empty = len(st.session_state.messages) == 0
    left, right = st.columns(2)
    left.button("New chat", icon=":material/add:", on_click=start_new_chat, disabled=empty,
                width="stretch")
    right.download_button("Save chat", chat_as_text(), "support-chat.txt", on_click="ignore",
                          icon=":material/download:", disabled=empty, width="stretch")

    with st.expander("What I know about", icon=":material/library_books:"):
        st.markdown("**From KDU**")
        show_documents("institutional")
        st.markdown("**General guidance**")
        show_documents("general")
    with st.expander("Privacy and limits", icon=":material/lock:"):
        st.markdown(ABOUT)
    with st.expander("Testing options", icon=":material/tune:"):
        use_ontology = st.toggle("Use the ontology", value=True)
        open_details = st.checkbox("Open the details of every answer")


# ---------- Chat, from top to bottom ----------

st.title(TITLE, anchor=False)
st.markdown(INTRODUCTION)

messages = st.session_state.messages
questions = [message for message in messages if message["role"] == "user"]
for message in messages:
    if message is questions[-1]:
        scroll_to_here(len(messages))
    show_message(message)

if messages and messages[-1]["role"] == "user":
    reply()
else:
    with st.container():    # one container, so the next message replaces all of it at once
        if messages:
            show_suggestions(messages[-1]["result"])
        else:
            show_welcome()
