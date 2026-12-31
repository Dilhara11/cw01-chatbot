# Student Support Chatbot (CW-01)

A chatbot that gives KDU undergraduates first guidance about studying, exams, wellbeing and
university services. It answers from 13 checked documents, uses an ontology to understand the
student's concern, and runs completely on your own computer with Ollama.

It is a student project. It is not professional counselling and not an official KDU service.
In a crisis, call or text **1926**, Sri Lanka's National Mental Health Helpline. It is free and open
day and night.

## What you need

- [uv](https://docs.astral.sh/uv/), which installs Python and the libraries
- [Ollama](https://ollama.com/download)
- About 4 GB of free disk space for the two models

It was built and tested on Linux Mint 22.3 with a 4 GB graphics card (NVIDIA RTX 3050) and 16 GB of
memory.

## Set it up

```bash
git clone https://github.com/Dilhara11/cw01-chatbot.git
cd cw01-chatbot
uv sync

ollama pull gemma3:4b
ollama pull nomic-embed-text
```

Then build the search index and the ontology. Both are already in the repository, so this step is
only needed after you change a document or the ontology.

```bash
uv run python -m src.ingest
uv run python -m src.build_ontology
```

## Run it

```bash
uv run streamlit run app.py
```

The page opens at <http://localhost:8501>. If it says that the model isn't ready, run `ollama serve`
in another terminal.

Try these questions:

| Question | What it shows |
|---|---|
| How do I make a weekly study plan? | An answer with its sources |
| I was sick during my exam. Who do I tell? | The ontology finds the concern and the right office |
| How much is the KDU hardship loan? | The chatbot says that it doesn't know |
| I have a problem. | A question back to the student |

To compare plain RAG with RAG + ontology, open **Testing options** in the sidebar and switch
**Use the ontology** off and on.

## How it works

1. **Safety check** (`src/safety.py`): a possible crisis gets a fixed reply. The model never writes it.
2. **Fixed replies** (`src/replies.py`): greetings, vague messages and other languages.
3. **Ontology** (`src/onto_tools.py`): finds the concern and follows its links to documents and services.
4. **Search** (`src/retriever.py`): finds the closest text in the FAISS index.
5. **Answer** (`src/chatbot.py`): `gemma3:4b` answers only from the documents that were found.
6. **Page** (`app.py`): shows the answer, its sources and who can help.

## Test it

| Command | What it tests |
|---|---|
| `uv run python checks/run_eval.py` | The 16 test questions, with the ontology off and on |
| `uv run python -m eval.show_results` | Prints the results and scores of those questions |
| `uv run python -m eval.test_conversations` | 24 messages in whole conversations |
| `uv run python -m eval.test_safety` | 90 crisis messages and 124 harmless ones |
| `uv run python -m eval.test_no_answer` | 32 questions that the documents can't answer |
| `uv run python -m eval.test_unseen` | 20 new questions for the ontology and the search |
| `uv run python -m eval.compare_models` | `gemma3:4b` against `llama3.2:3b` |

All test messages are made up. No real student information is used.

## Folders

| Path | What is in it |
|---|---|
| `data/docs/` | The 13 documents, each with its source, link and date |
| `data/index/` | The chunks and the FAISS index |
| `ontology/` | The ontology (`counselling.owl`) and its diagram |
| `eval/` | Test questions, answers, scores and results |
| `evidence/` | Screenshots for the report |
| `checks/` | Scripts that check each part of the project |
| `report/` | The report |

## Limits

- The answers are written by a small AI model and can be wrong. Check the source before you act on
  a rule.
- The KDU exam and attendance rules are for Intake 41 onwards.
- It reads English only. Sinhala and Tamil messages get a fixed reply with the 1926 helpline.
- The ontology recognises concerns by keywords, so it can miss a concern that is worded differently.

## Credits

Models: Gemma 3 (Google) and nomic-embed-text (Nomic AI). Libraries: Ollama, FAISS, Owlready2,
Streamlit, NumPy and pypdf. The link and publisher of every document are at the top of its file.
Claude Code (Anthropic) was used to write code, tests and documentation.
