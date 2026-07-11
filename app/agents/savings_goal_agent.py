"""
Savings Goal Planner Agent.

Computes the monthly contribution required to reach a savings goal by a
target date, optionally accounting for an expected annual return
(future-value-of-annuity formula) so a goal invested in, say, a mutual
fund or RD is calculated correctly rather than as flat division.
"""


def calculate_monthly_contribution(
    goal_amount: float,
    months_remaining: int,
    current_savings: float = 0,
    annual_return_pct: float = 0,
) -> dict:
    months_remaining = max(months_remaining, 1)
    remaining_target = max(goal_amount - current_savings, 0)

    monthly_rate = (annual_return_pct / 12) / 100

    if monthly_rate == 0:
        required_monthly = remaining_target / months_remaining
    else:
        # Future value of an annuity, solved for the payment amount
        factor = ((1 + monthly_rate) ** months_remaining - 1) / monthly_rate
        required_monthly = remaining_target / factor

    return {
        "goal_amount": goal_amount,
        "current_savings": current_savings,
        "months_remaining": months_remaining,
        "annual_return_pct": annual_return_pct,
        "required_monthly_contribution": round(required_monthly, 2),
    }
