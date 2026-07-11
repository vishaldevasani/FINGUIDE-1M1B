"""
Planner Agent (orchestrator).

This is the coordination layer described in the architecture diagram:

    User -> Flask -> Planner Agent -> {specialist agents} -> IBM Granite -> Response Agent

It never talks to the user directly. Its job is purely to route: detect
intent, call the right specialist(s) for structured data, pull RAG
context, and hand everything to the Response Agent for the final
natural-language reply.
"""

import logging

from app.agents import budget_agent, health_agent, knowledge_agent, loan_agent, scam_agent, scheme_agent
from app.agents.intent_agent import detect_intent
from app.agents.response_agent import synthesize_response

logger = logging.getLogger(__name__)


def handle_message(message: str, structured_data: dict = None) -> dict:
    """
    Route a single chat message through the full agent pipeline.

    `structured_data` carries any form-based input already collected by
    the frontend (e.g. income/expenses for a budget question), so the
    Planner doesn't need to re-extract numbers the UI already has.
    """
    structured_data = structured_data or {}

    try:
        intent = detect_intent(message)
    except Exception:
        logger.exception("Intent detection failed — defaulting to general_knowledge")
        intent = "general_knowledge"

    logger.info("Planner routed message to intent=%s", intent)

    try:
        retrieved_context = knowledge_agent.retrieve_context(message)
    except Exception:
        logger.exception("RAG context retrieval failed — continuing without it")
        retrieved_context = "No supporting documents were retrieved for this query."

    agent_output = _dispatch_specialist(intent, message, structured_data)

    try:
        final_reply = synthesize_response(
            user_message=message,
            intent=intent,
            retrieved_context=retrieved_context,
            agent_output=agent_output,
        )
    except Exception:
        logger.exception("Response synthesis failed for intent=%s", intent)
        final_reply = (
            "I ran into an issue putting together a full answer just now. "
            "Could you try rephrasing your question, or ask again in a moment?"
        )

    return {
        "intent": intent,
        "reply": final_reply,
        "agent_output": agent_output,
    }


def _dispatch_specialist(intent: str, message: str, data: dict) -> str:
    """Call the specialist agent matching `intent` and return a text summary."""
    try:
        if intent == "budget" and {"monthly_income", "fixed_expenses", "variable_expenses"} <= data.keys():
            allocation = budget_agent.calculate_allocation(
                monthly_income=data["monthly_income"],
                fixed_expenses=data["fixed_expenses"],
                variable_expenses=data["variable_expenses"],
                savings_target_pct=data.get("savings_target_pct"),
            )
            return str(allocation)

        if intent == "loan" and {"principal", "annual_rate_pct", "tenure_years"} <= data.keys():
            emi = loan_agent.calculate_emi(
                principal=data["principal"],
                annual_rate_pct=data["annual_rate_pct"],
                tenure_years=data["tenure_years"],
            )
            return str(emi)

        if intent == "scam" and data.get("pasted_text"):
            analysis = scam_agent.analyze_message(data["pasted_text"])
            return str(analysis)

        if intent == "government_scheme" and data.get("profile"):
            schemes = scheme_agent.get_schemes_for_profile(data["profile"])
            return str(schemes)

        if intent == "financial_health" and {
            "monthly_income", "monthly_expenses", "total_debt", "liquid_savings"
        } <= data.keys():
            health = health_agent.calculate_financial_health(
                monthly_income=data["monthly_income"],
                monthly_expenses=data["monthly_expenses"],
                total_debt=data["total_debt"],
                liquid_savings=data["liquid_savings"],
            )
            return str(health)

    except Exception as exc:  # noqa: BLE001
        logger.exception("Specialist agent failed for intent=%s: %s", intent, exc)
        return "The specialist calculator could not run with the given inputs."

    return ""
