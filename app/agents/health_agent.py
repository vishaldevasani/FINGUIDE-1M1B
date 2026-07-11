"""
Financial Health Agent.

Produces a composite 0-100 financial health score from a small set of
inputs, using transparent weighted sub-scores rather than a single
opaque LLM judgement — important for a financial-literacy product
where users need to trust and act on the number.
"""


def calculate_financial_health(
    monthly_income: float,
    monthly_expenses: float,
    total_debt: float,
    liquid_savings: float,
) -> dict:
    monthly_income = max(monthly_income, 1)  # guard against div-by-zero

    savings_rate = (monthly_income - monthly_expenses) / monthly_income
    savings_score = max(0, min(100, savings_rate * 250))  # 40% savings rate -> 100

    debt_ratio = total_debt / (monthly_income * 12) if monthly_income else 0
    debt_score = max(0, 100 - debt_ratio * 100)

    emergency_fund_months = liquid_savings / monthly_expenses if monthly_expenses else 0
    emergency_score = max(0, min(100, (emergency_fund_months / 6) * 100))

    overall_score = round(
        savings_score * 0.4 + debt_score * 0.35 + emergency_score * 0.25, 1
    )

    return {
        "overall_score": overall_score,
        "savings_score": round(savings_score, 1),
        "debt_score": round(debt_score, 1),
        "emergency_fund_score": round(emergency_score, 1),
        "debt_to_income_ratio": round(debt_ratio, 2),
        "emergency_fund_months_covered": round(emergency_fund_months, 1),
        "rating": _rating_for_score(overall_score),
    }


def _rating_for_score(score: float) -> str:
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Needs Attention"
    return "At Risk"
