"""Compare two local models on the same conversations.

The prompts were written for gemma3:4b, so this comparison is a little unfair to the other model.

Run: uv run python -m eval.compare_models     (about three minutes)
"""
import ollama

from eval.test_conversations import CONVERSATIONS, test_conversation
from src import chatbot, safety

MODELS = ["gemma3:4b", "llama3.2:3b"]
PROMPT = "Write a paragraph of about 100 words about how students can plan their week."


def measure_speed(model):
    """Return how many tokens the model writes in one second."""
    options = {"temperature": 0, "seed": 42}
    ollama.generate(model=model, prompt=PROMPT, options=options)    # load the model first
    result = ollama.generate(model=model, prompt=PROMPT, options=options)
    return result["eval_count"] / (result["eval_duration"] / 1_000_000_000)


def main():
    results = []
    for model in MODELS:
        print(f"\n===== {model} =====")
        chatbot.MODEL = model
        safety.MODEL = model

        right = 0
        total = 0
        for name, lines in CONVERSATIONS.items():
            print(f"\n{name}")
            right += test_conversation(lines)
            total += len(lines)
        results.append((model, right, total, measure_speed(model)))

    print("\nmodel          right replies   tokens per second")
    for model, right, total, speed in results:
        print(f"{model:<15}{right:>2} of {total:<9}{speed:>6.1f}")


if __name__ == "__main__":
    main()
