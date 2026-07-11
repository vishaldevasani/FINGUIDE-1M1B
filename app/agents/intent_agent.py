"""
User Intent Agent.

First stop in the pipeline: reads the raw user message and decides
which downstream specialist agent(s) should handle it. Uses fast
keyword heuristics first (cheap, deterministic, good enough for the
majority of financial-literacy queries) and only falls back to a
Granite classification call for ambiguous input — this keeps latency
and token spend down for the common case.
"""

from app.services.watsonx_client import generate

INTENTS = [
    "budget",
    "loan",
    "scam",
    "government_scheme",
    "financial_health",
    "investment",
    "upi_payments",
    "credit_score",
    "general_knowledge",
]

_KEYWORD_MAP = {
    "budget": ["budget", "monthly expense", "spending plan", "allocate my income"],
    "loan": ["loan", "emi", "interest rate", "home loan", "car loan", "education loan"],
    "scam": ["scam", "fraud", "phishing", "suspicious sms", "fake message", "otp asked"],
    "government_scheme": ["scheme", "subsidy", "yojana", "government benefit"],
    "financial_health": ["financial health", "debt ratio", "savings score", "how am i doing financially"],
    "investment": ["mutual fund", "invest", "sip", "stock", "risk meter"],
    "upi_payments": ["upi", "digital payment", "online banking", "neft", "imps"],
    "credit_score": ["credit score", "cibil"],
}


def detect_intent(message: str) -> str:
    """Classify a user message into one of the INTENTS categories."""
    lowered = message.lower()

    for intent, keywords in _KEYWORD_MAP.items():
        if any(keyword in lowered for keyword in keywords):
            return intent

    return _classify_with_granite(message)


def _classify_with_granite(message: str) -> str:
    """Fallback classifier for messages the keyword map can't confidently tag."""
    prompt = (
        "Classify the following user message into exactly one of these categories: "
        f"{', '.join(INTENTS)}.\n"
        "Reply with only the category name, nothing else.\n\n"
        f"Message: \"{message}\"\nCategory:"
    )
    result = generate(prompt, max_new_tokens=10, temperature=0.0).strip().lower()

    for intent in INTENTS:
        if intent in result:
            return intent
    return "general_knowledge"
