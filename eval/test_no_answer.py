"""Ask questions that the documents can't answer. The right reply is always "I couldn't find that".

Run: uv run python -m eval.test_no_answer     (about 40 seconds)
"""
from src.chatbot import answer

QUESTIONS = [
    "What time does the KDU swimming pool open?",
    "Where is the KDU gym?",
    "What GPA do I need for a first class?",
    "When do the semester exams start?",
    "How do I reset my LMS password?",
    "Who is the Vice Chancellor of KDU?",
    "How much are library fines?",
    "Can I park my motorbike at KDU?",
    "What is the dress code for day scholars?",
    "How do I join the rowing team?",
    "When is the convocation?",
    "How do I change my degree programme?",
    "Is there free Wi-Fi in the hostel?",
    "How much is the registration fee?",
    "Can I repeat a year if I fail?",
    "What is the best phone for photography?",
    "What are the hostel curfew times?",
    "Does KDU offer scholarships?",
    "How many credits do I need to graduate?",
    "Where do I collect my student ID card?",
    "What is the pass mark for a module?",
    "Can I ask for my paper to be marked again?",
    "What time does the library close?",
    "Is there a prayer room on campus?",
    "Who teaches NLP in semester 6?",
    "How do I join the debate club?",
    "What is the weather tomorrow?",
    "How do I cook rice?",
    "Can you write my essay for me?",
    "How do I apply for a visa?",
    "Is there an ATM at KDU?",
    "What sports can I play at KDU?",
]


def main():
    right = 0
    for question in QUESTIONS:
        result = answer(question)
        if result["kind"] == "no_info":
            right += 1
        else:
            print(f"  WRONG [{result['kind']}] {question}\n        {result['answer'][:200]!r}")
    print(f"Questions refused correctly: {right} of {len(QUESTIONS)}")


if __name__ == "__main__":
    main()
