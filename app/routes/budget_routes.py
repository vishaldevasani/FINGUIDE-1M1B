"""Budget planning API — powers the Budget Calculator and Savings Goal Planner widgets."""

import logging

from flask import Blueprint, jsonify, request

from app import db
from app.agents import budget_agent
from app.models.models import BudgetPlan, User
from app.utils.validation import ValidationError, safe_float

logger = logging.getLogger(__name__)

budget_bp = Blueprint("budget", __name__)


@budget_bp.route("/calculate", methods=["POST"])
def calculate_budget():
    payload = request.get_json(silent=True) or {}

    try:
        monthly_income = safe_float(payload, "monthly_income")
        fixed_expenses = safe_float(payload, "fixed_expenses")
        variable_expenses = safe_float(payload, "variable_expenses")
        savings_target_pct = safe_float(payload, "savings_target_pct", default=None, required=False)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    if monthly_income < 0 or fixed_expenses < 0 or variable_expenses < 0:
        return jsonify({"error": "income and expenses must be zero or positive"}), 400

    try:
        allocation = budget_agent.calculate_allocation(
            monthly_income=monthly_income,
            fixed_expenses=fixed_expenses,
            variable_expenses=variable_expenses,
            savings_target_pct=savings_target_pct,
        )
        advice = budget_agent.generate_budget_advice(allocation, goals=payload.get("goals", ""))
    except Exception:
        logger.exception("Budget calculation failed")
        return jsonify({"error": "Could not calculate your budget right now. Please try again."}), 500

    session_token = payload.get("session_token")
    if session_token:
        try:
            user = User.query.filter_by(session_token=session_token).first()
            if user:
                db.session.add(
                    BudgetPlan(
                        user_id=user.id,
                        monthly_income=allocation["monthly_income"],
                        fixed_expenses=allocation["fixed_expenses"],
                        variable_expenses=allocation["variable_expenses"],
                        savings_target_pct=allocation["savings_rate_pct"],
                        emergency_fund_months=6,
                        recommended_allocation=allocation,
                    )
                )
                db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Failed to save budget plan for session_token=%s", session_token)
            # Non-fatal — the user still gets their calculation, it just won't persist.

    return jsonify({"allocation": allocation, "advice": advice})
