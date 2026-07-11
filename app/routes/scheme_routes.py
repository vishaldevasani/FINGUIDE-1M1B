"""Government Scheme Finder API."""

import logging

from flask import Blueprint, jsonify, request

from app.agents import scheme_agent

logger = logging.getLogger(__name__)

scheme_bp = Blueprint("scheme", __name__)


@scheme_bp.route("/find", methods=["GET"])
def find_schemes():
    profile = request.args.get("profile", "general")
    try:
        schemes = scheme_agent.get_schemes_for_profile(profile)
    except Exception:
        logger.exception("Scheme lookup failed for profile=%s", profile)
        return jsonify({"error": "Could not look up schemes right now."}), 500
    return jsonify({"profile": profile, "schemes": schemes})
