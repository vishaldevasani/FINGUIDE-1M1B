"""
Scam Detection Agent.

Risk scoring combines transparent, auditable rules (regex / keyword
signals commonly seen in UPI and banking fraud in India) with a
Granite-generated explanation. The rule layer means the risk score is
never a black box — every point is traceable to a concrete signal.
"""

import re

from app.services.watsonx_client import generate

_HIGH_RISK_KEYWORDS = [
    "kyc update", "kyc expire", "block your account", "account suspended",
    "click here immediately", "otp share", "share your otp", "urgent action required",
    "prize winner", "lottery", "lucky draw", "refund pending", "cashback claim",
    "verify your upi pin", "enter your pin", "customer care number",
]

_MEDIUM_RISK_KEYWORDS = [
    "limited time", "act now", "congratulations", "claim now", "free gift",
]

_URL_SHORTENER_PATTERN = re.compile(r"(bit\.ly|tinyurl|t\.co|shorturl|is\.gd)", re.I)
_SUSPICIOUS_TLD_PATTERN = re.compile(r"\.(xyz|top|club|info|loan|work)\b", re.I)
_PHONE_NUMBER_PATTERN = re.compile(r"\b\d{10}\b")


def analyze_message(text: str) -> dict:
    """
    Score a pasted SMS / email / WhatsApp message / URL for scam risk.

    Returns a structured breakdown so the frontend can render a risk
    meter plus the specific reasons behind the score.
    """
    lowered = text.lower()
    reasons = []
    score = 0

    for kw in _HIGH_RISK_KEYWORDS:
        if kw in lowered:
            score += 25
            reasons.append(f"Contains high-risk phrase: '{kw}'")

    for kw in _MEDIUM_RISK_KEYWORDS:
        if kw in lowered:
            score += 10
            reasons.append(f"Contains pressure/urgency phrase: '{kw}'")

    if _URL_SHORTENER_PATTERN.search(text):
        score += 20
        reasons.append("Contains a shortened URL, which hides the real destination")

    if _SUSPICIOUS_TLD_PATTERN.search(text):
        score += 15
        reasons.append("Contains a domain ending commonly abused by scammers")

    if _PHONE_NUMBER_PATTERN.search(text) and any(k in lowered for k in ["call", "contact", "helpline"]):
        score += 10
        reasons.append("Asks you to call an unverified number directly")

    if "otp" in lowered and ("share" in lowered or "send" in lowered):
        score += 30
        reasons.append("Explicitly asks you to share an OTP — banks never do this")

    score = min(score, 100)

    if score >= 60:
        verdict = "Likely Scam"
    elif score >= 30:
        verdict = "Suspicious — Verify Before Acting"
    else:
        verdict = "Likely Safe"

    return {
        "verdict": verdict,
        "risk_score": score,
        "reasons": reasons or ["No known scam signals detected in the text."],
    }


def generate_recommendation(analysis: dict, original_text: str) -> str:
    prompt = f"""You are a cyber-fraud awareness assistant for Indian users.
Given this scam analysis, write a short (max 120 words) plain-language
recommendation on what the user should do next. Be direct and reassuring,
not alarmist. Never ask the user to reveal any personal or banking details.

Analysis:
Verdict: {analysis['verdict']}
Risk score: {analysis['risk_score']}/100
Reasons: {analysis['reasons']}

Original message (for context only, do not repeat it verbatim):
{original_text[:200]}

Recommendation:"""
    return generate(prompt, max_new_tokens=250, temperature=0.4)
