"""Scam detection API — powers the Fraud Alert / SMS-scam checker widget."""

import logging

from flask import Blueprint, jsonify, request

from app.agents import scam_agent

logger = logging.getLogger(__name__)

scam_bp = Blueprint("scam", __name__)

_MAX_TEXT_LENGTH = 3000


@scam_bp.route("/analyze", methods=["POST"])
def analyze():
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()

    if not text:
        return jsonify({"error": "text field is required"}), 400

    if len(text) > _MAX_TEXT_LENGTH:
        text = text[:_MAX_TEXT_LENGTH]

    try:
        analysis = scam_agent.analyze_message(text)
    except Exception:
        logger.exception("Scam rule-based analysis failed")
        return jsonify({"error": "Could not analyze that message right now. Please try again."}), 500

    try:
        recommendation = scam_agent.generate_recommendation(analysis, text)
    except Exception:
        logger.exception("Scam recommendation generation failed")
        recommendation = (
            "Based on the risk signals found, treat this message with caution and avoid "
            "clicking links or sharing any personal or banking details."
        )

    return jsonify({**analysis, "recommendation": recommendation})
