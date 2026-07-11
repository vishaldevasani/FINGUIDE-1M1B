"""
Financial Quiz Agent.

Holds a curated question bank per topic and scores submitted answers.
Kept as static, hand-authored content (rather than LLM-generated on the
fly) so scoring is deterministic and the same question set can't drift
between a user's quiz attempt and its scoring.
"""

_QUESTION_BANK = {
    "upi_and_payments": [
        {
            "id": "q1",
            "question": "What should you do if someone calls claiming to be your bank and asks for your UPI PIN?",
            "options": ["Share it since they said they're from the bank", "Never share it — banks never ask for PINs or OTPs", "Share only the first digit", "Ask them to call back later"],
            "answer_index": 1,
        },
        {
            "id": "q2",
            "question": "What is a Virtual Payment Address (VPA) in UPI?",
            "options": ["Your bank account number", "An identifier like name@bank used instead of account details", "Your ATM card number", "Your mobile IMEI number"],
            "answer_index": 1,
        },
        {
            "id": "q3",
            "question": "Scanning a QR code to 'receive' money is:",
            "options": ["A normal way UPI works", "Not how UPI works — a common scam pattern", "Only safe on weekends", "Required for cashback offers"],
            "answer_index": 1,
        },
    ],
    "budgeting": [
        {
            "id": "q4",
            "question": "In the 50/30/20 budgeting rule, what does the 20% typically represent?",
            "options": ["Entertainment spending", "Savings and debt repayment", "Rent", "Groceries"],
            "answer_index": 1,
        },
        {
            "id": "q5",
            "question": "How many months of expenses is a common emergency fund target?",
            "options": ["1 month", "3-6 months", "12 months", "No target needed"],
            "answer_index": 1,
        },
    ],
    "credit_and_loans": [
        {
            "id": "q6",
            "question": "A credit score above roughly 750 is generally considered:",
            "options": ["Poor", "Average", "Good", "Irrelevant to loans"],
            "answer_index": 2,
        },
        {
            "id": "q7",
            "question": "In an EMI, what typically happens to the interest-vs-principal split over the loan tenure?",
            "options": ["Stays exactly equal throughout", "Interest portion is higher early on, principal portion grows later", "Principal portion is always fixed", "Interest is only charged in the final year"],
            "answer_index": 1,
        },
    ],
}


def get_quiz(topic: str) -> list[dict]:
    """Return quiz questions for a topic, without revealing answer indices."""
    questions = _QUESTION_BANK.get(topic, [])
    return [{"id": q["id"], "question": q["question"], "options": q["options"]} for q in questions]


def score_quiz(topic: str, answers: dict) -> dict:
    """
    answers: {"q1": 1, "q2": 0, ...} — question id -> selected option index
    """
    questions = _QUESTION_BANK.get(topic, [])
    total = len(questions)
    correct = 0
    breakdown = []

    for q in questions:
        selected = answers.get(q["id"])
        is_correct = selected == q["answer_index"]
        if is_correct:
            correct += 1
        breakdown.append(
            {
                "id": q["id"],
                "question": q["question"],
                "correct": is_correct,
                "correct_answer": q["options"][q["answer_index"]],
            }
        )

    return {"topic": topic, "score": correct, "total": total, "breakdown": breakdown}


def list_topics() -> list[str]:
    return list(_QUESTION_BANK.keys())
