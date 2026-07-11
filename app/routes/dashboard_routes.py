"""
Dashboard API — financial health score, EMI calculator, and downloadable
PDF report generation.
"""

import logging
import os
import uuid

from flask import Blueprint, jsonify, request, send_from_directory

from app import db
from app.agents import health_agent, loan_agent
from app.models.models import FinancialReport, User
from app.utils.pdf_report import build_financial_report_pdf
from app.utils.validation import ValidationError, safe_float

logger = logging.getLogger(__name__)

dashboard_bp = Blueprint("dashboard", __name__)

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "static", "reports")


@dashboard_bp.route("/health-score", methods=["POST"])
def health_score():
    payload = request.get_json(silent=True) or {}
    required = ["monthly_income", "monthly_expenses", "total_debt", "liquid_savings"]
    missing = [f for f in required if f not in payload]
    if missing:
        return jsonify({"error": f"Missing fields: {missing}"}), 400

    try:
        monthly_income = safe_float(payload, "monthly_income")
        monthly_expenses = safe_float(payload, "monthly_expenses")
        total_debt = safe_float(payload, "total_debt")
        liquid_savings = safe_float(payload, "liquid_savings")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        result = health_agent.calculate_financial_health(
            monthly_income=monthly_income,
            monthly_expenses=monthly_expenses,
            total_debt=total_debt,
            liquid_savings=liquid_savings,
        )
    except Exception:
        logger.exception("Financial health calculation failed")
        return jsonify({"error": "Could not calculate your financial health score right now."}), 500

    return jsonify(result)


@dashboard_bp.route("/emi-calculator", methods=["POST"])
def emi_calculator():
    payload = request.get_json(silent=True) or {}
    required = ["principal", "annual_rate_pct", "tenure_years"]
    missing = [f for f in required if f not in payload]
    if missing:
        return jsonify({"error": f"Missing fields: {missing}"}), 400

    try:
        principal = safe_float(payload, "principal")
        annual_rate_pct = safe_float(payload, "annual_rate_pct")
        tenure_years = safe_float(payload, "tenure_years")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    if principal <= 0 or tenure_years <= 0:
        return jsonify({"error": "principal and tenure_years must be greater than zero"}), 400

    try:
        result = loan_agent.calculate_emi(
            principal=principal,
            annual_rate_pct=annual_rate_pct,
            tenure_years=tenure_years,
        )
    except ZeroDivisionError:
        return jsonify({"error": "tenure_years is too small to calculate an EMI"}), 400
    except Exception:
        logger.exception("EMI calculation failed")
        return jsonify({"error": "Could not calculate your EMI right now."}), 500

    return jsonify(result)


@dashboard_bp.route("/report/generate", methods=["POST"])
def generate_report():
    payload = request.get_json(silent=True) or {}
    session_token = payload.get("session_token")

    try:
        monthly_income = safe_float(payload, "monthly_income", default=0, required=False)
        monthly_expenses = safe_float(payload, "monthly_expenses", default=0, required=False)
        total_debt = safe_float(payload, "total_debt", default=0, required=False)
        liquid_savings = safe_float(payload, "liquid_savings", default=0, required=False)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    normalized_inputs = {
        "monthly_income": monthly_income,
        "monthly_expenses": monthly_expenses,
        "total_debt": total_debt,
        "liquid_savings": liquid_savings,
    }

    try:
        health = health_agent.calculate_financial_health(
            monthly_income=monthly_income,
            monthly_expenses=monthly_expenses,
            total_debt=total_debt,
            liquid_savings=liquid_savings,
        )

        os.makedirs(REPORTS_DIR, exist_ok=True)
        filename = f"finguide_report_{uuid.uuid4().hex[:8]}.pdf"
        filepath = os.path.join(REPORTS_DIR, filename)
        build_financial_report_pdf(filepath, health, normalized_inputs)
    except Exception:
        logger.exception("Failed to generate financial report PDF")
        return jsonify({"error": "Could not generate your report right now. Please try again."}), 500

    try:
        user = User.query.filter_by(session_token=session_token).first() if session_token else None
        if user:
            db.session.add(
                FinancialReport(
                    user_id=user.id,
                    financial_health_score=health["overall_score"],
                    savings_score=health["savings_score"],
                    debt_ratio=health["debt_to_income_ratio"],
                    report_path=filename,
                )
            )
            db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Failed to save report record for session_token=%s", session_token)
        # Non-fatal — the PDF was generated successfully, it just won't show in history.

    return jsonify({"health": health, "report_url": f"/static/reports/{filename}"})


@dashboard_bp.route("/report/<path:filename>", methods=["GET"])
def download_report(filename: str):
    try:
        return send_from_directory(REPORTS_DIR, filename, as_attachment=True)
    except FileNotFoundError:
        return jsonify({"error": "Report not found"}), 404
