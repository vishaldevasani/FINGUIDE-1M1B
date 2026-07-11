"""
Loan Advisor Agent.

EMI is computed with the standard amortization formula rather than
delegated to the LLM, for the same accuracy reasons as the Budget
Agent. Granite is used only for the explanatory layer on top.
"""

from app.services.watsonx_client import generate


def calculate_emi(principal: float, annual_rate_pct: float, tenure_years: float) -> dict:
    """
    Standard reducing-balance EMI calculation.

    EMI = P * r * (1+r)^n / ((1+r)^n - 1)
    where r is the monthly interest rate and n the number of months.
    """
    monthly_rate = (annual_rate_pct / 12) / 100
    months = int(round(tenure_years * 12))

    if monthly_rate == 0:
        emi = principal / months
    else:
        factor = (1 + monthly_rate) ** months
        emi = principal * monthly_rate * factor / (factor - 1)

    total_payment = emi * months
    total_interest = total_payment - principal

    return {
        "principal": principal,
        "annual_rate_pct": annual_rate_pct,
        "tenure_years": tenure_years,
        "monthly_emi": round(emi, 2),
        "total_payment": round(total_payment, 2),
        "total_interest": round(total_interest, 2),
    }


def explain_loan(loan_type: str, emi_breakdown: dict, context: str = "") -> str:
    prompt = f"""You are a financial literacy assistant for Indian users.
Explain this {loan_type} in simple language (max 180 words): what the EMI
means, what portion goes to interest vs principal early on, and one
practical tip for reducing total interest paid. Use the exact numbers
given — do not recalculate.

Loan details:
{emi_breakdown}

Reference context (may be empty):
{context}

Explanation:"""
    return generate(prompt, max_new_tokens=350, temperature=0.5)
