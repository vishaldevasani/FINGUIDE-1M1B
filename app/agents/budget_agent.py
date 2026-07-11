"""
Budget Planning Agent.

Deliberately computes the allocation with plain arithmetic rather than
asking the LLM to "do the math" — Granite is used only to turn the
already-correct numbers into a personalised explanation. This avoids
the classic failure mode of LLM-generated financial figures being
subtly wrong.
"""

from app.services.watsonx_client import generate

# 50/30/20-inspired baseline, adjusted per user inputs
_DEFAULT_NEEDS_PCT = 0.50
_DEFAULT_WANTS_PCT = 0.30
_DEFAULT_SAVINGS_PCT = 0.20


def calculate_allocation(
    monthly_income: float,
    fixed_expenses: float,
    variable_expenses: float,
    savings_target_pct: float = None,
) -> dict:
    """Return a structured budget allocation for the given inputs."""
    savings_pct = (savings_target_pct or _DEFAULT_SAVINGS_PCT * 100) / 100
    remaining_after_savings = monthly_income * (1 - savings_pct)

    needs_share = fixed_expenses
    wants_share = max(remaining_after_savings - fixed_expenses, 0)
    savings_amount = monthly_income * savings_pct
    leftover = monthly_income - fixed_expenses - variable_expenses - savings_amount

    emergency_fund_target = fixed_expenses * 6  # standard 6-month buffer

    return {
        "monthly_income": monthly_income,
        "fixed_expenses": fixed_expenses,
        "variable_expenses": variable_expenses,
        "recommended_savings": round(savings_amount, 2),
        "recommended_wants_budget": round(wants_share, 2),
        "leftover_or_shortfall": round(leftover, 2),
        "emergency_fund_target": round(emergency_fund_target, 2),
        "savings_rate_pct": round(savings_pct * 100, 1),
    }


def generate_budget_advice(allocation: dict, goals: str = "") -> str:
    """Ask Granite to turn the computed numbers into personalised advice."""
    prompt = f"""You are a financial literacy assistant for Indian users.
Given this computed monthly budget allocation, write a short, encouraging,
plain-language explanation (max 150 words). Do not change any numbers —
only explain and give 2-3 practical tips. Mention the emergency fund target.

Allocation:
{allocation}

User's stated goals: {goals or 'not specified'}

Explanation:"""
    return generate(prompt, max_new_tokens=300, temperature=0.5)
