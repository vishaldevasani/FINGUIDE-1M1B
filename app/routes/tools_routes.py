"""
Extra financial tools: Investment Risk Meter, Savings Goal Planner,
and Expense Tracker.
"""

import logging

from flask import Blueprint, jsonify, request

from app import db
from app.agents import investment_agent, savings_goal_agent
from app.models.models import ExpenseEntry, User
from app.utils.validation import ValidationError, safe_float, safe_int

logger = logging.getLogger(__name__)

tools_bp = Blueprint("tools", __name__)


@tools_bp.route("/investment-risk", methods=["POST"])
def investment_risk():
    payload = request.get_json(silent=True) or {}
    required = ["age_bracket", "horizon_years", "drop_reaction"]
    missing = [f for f in required if f not in payload]
    if missing:
        return jsonify({"error": f"Missing fields: {missing}"}), 400

    try:
        horizon_years = safe_float(payload, "horizon_years")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        result = investment_agent.calculate_risk_profile(
            age_bracket=payload["age_bracket"],
            horizon_years=horizon_years,
            drop_reaction=payload["drop_reaction"],
        )
    except Exception:
        logger.exception("Investment risk calculation failed")
        return jsonify({"error": "Could not calculate your risk profile right now."}), 500

    return jsonify(result)


@tools_bp.route("/savings-goal", methods=["POST"])
def savings_goal():
    payload = request.get_json(silent=True) or {}
    required = ["goal_amount", "months_remaining"]
    missing = [f for f in required if f not in payload]
    if missing:
        return jsonify({"error": f"Missing fields: {missing}"}), 400

    try:
        goal_amount = safe_float(payload, "goal_amount")
        months_remaining = safe_int(payload, "months_remaining")
        current_savings = safe_float(payload, "current_savings", default=0, required=False)
        annual_return_pct = safe_float(payload, "annual_return_pct", default=0, required=False)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        result = savings_goal_agent.calculate_monthly_contribution(
            goal_amount=goal_amount,
            months_remaining=months_remaining,
            current_savings=current_savings,
            annual_return_pct=annual_return_pct,
        )
    except Exception:
        logger.exception("Savings goal calculation failed")
        return jsonify({"error": "Could not calculate your savings plan right now."}), 500

    return jsonify(result)


@tools_bp.route("/expenses", methods=["POST"])
def add_expense():
    payload = request.get_json(silent=True) or {}
    session_token = payload.get("session_token")
    category = payload.get("category")
    amount = payload.get("amount")

    if not session_token or not category or amount is None:
        return jsonify({"error": "session_token, category, and amount are required"}), 400

    try:
        amount = safe_float(payload, "amount")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        user = User.query.filter_by(session_token=session_token).first()
        if user is None:
            user = User(session_token=session_token)
            db.session.add(user)
            db.session.commit()

        entry = ExpenseEntry(user_id=user.id, category=category, amount=amount, note=payload.get("note", ""))
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Failed to save expense entry for session_token=%s", session_token)
        return jsonify({"error": "Could not save that expense right now. Please try again."}), 500

    return jsonify({"id": entry.id, "category": entry.category, "amount": entry.amount})


@tools_bp.route("/expenses/<session_token>", methods=["GET"])
def list_expenses(session_token: str):
    try:
        user = User.query.filter_by(session_token=session_token).first()
        if user is None:
            return jsonify({"expenses": [], "total": 0, "by_category": {}})

        entries = ExpenseEntry.query.filter_by(user_id=user.id).order_by(ExpenseEntry.created_at.desc()).all()
    except Exception:
        logger.exception("Failed to load expenses for session_token=%s", session_token)
        return jsonify({"error": "Could not load your expenses right now."}), 500

    by_category = {}
    for e in entries:
        by_category[e.category] = by_category.get(e.category, 0) + e.amount

    return jsonify(
        {
            "expenses": [
                {"id": e.id, "category": e.category, "amount": e.amount, "note": e.note, "created_at": e.created_at.isoformat()}
                for e in entries
            ],
            "total": sum(e.amount for e in entries),
            "by_category": by_category,
        }
    )
