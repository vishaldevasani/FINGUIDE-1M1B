"""
Investment Risk Meter Agent.

Produces a simple, transparent risk profile from a short questionnaire
(age bracket, investment horizon, and reaction to a hypothetical 20%
drop) and maps it to a suggested asset-allocation split. This is a
literacy tool, not investment advice — the disclaimer is enforced in
both the API layer and the generated explanation.
"""

_RISK_PROFILES = {
    "conservative": {"equity": 20, "debt": 65, "gold": 15},
    "moderate": {"equity": 50, "debt": 40, "gold": 10},
    "aggressive": {"equity": 75, "debt": 20, "gold": 5},
}


def calculate_risk_profile(age_bracket: str, horizon_years: float, drop_reaction: str) -> dict:
    """
    age_bracket: "18-25" | "26-35" | "36-50" | "50+"
    horizon_years: investment time horizon
    drop_reaction: "sell" | "wait" | "buy_more"
    """
    score = 0

    age_points = {"18-25": 3, "26-35": 3, "36-50": 2, "50+": 1}
    score += age_points.get(age_bracket, 2)

    if horizon_years >= 10:
        score += 3
    elif horizon_years >= 5:
        score += 2
    else:
        score += 1

    reaction_points = {"sell": 1, "wait": 2, "buy_more": 3}
    score += reaction_points.get(drop_reaction, 2)

    if score <= 4:
        profile = "conservative"
    elif score <= 7:
        profile = "moderate"
    else:
        profile = "aggressive"

    return {
        "risk_score": score,
        "risk_profile": profile,
        "suggested_allocation": _RISK_PROFILES[profile],
    }
