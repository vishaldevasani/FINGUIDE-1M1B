"""Financial Literacy Quiz API."""

import logging

from flask import Blueprint, jsonify, request

from app import db
from app.agents import quiz_agent
from app.models.models import QuizScore, User

logger = logging.getLogger(__name__)

quiz_bp = Blueprint("quiz", __name__)


@quiz_bp.route("/topics", methods=["GET"])
def topics():
    return jsonify({"topics": quiz_agent.list_topics()})


@quiz_bp.route("/<topic>", methods=["GET"])
def get_quiz(topic: str):
    questions = quiz_agent.get_quiz(topic)
    if not questions:
        return jsonify({"error": f"No quiz found for topic '{topic}'"}), 404
    return jsonify({"topic": topic, "questions": questions})


@quiz_bp.route("/<topic>/submit", methods=["POST"])
def submit_quiz(topic: str):
    payload = request.get_json(silent=True) or {}
    answers = payload.get("answers", {})
    session_token = payload.get("session_token")

    if not isinstance(answers, dict):
        return jsonify({"error": "'answers' must be an object of question_id -> selected_index"}), 400

    result = quiz_agent.score_quiz(topic, answers)
    if result["total"] == 0:
        return jsonify({"error": f"No quiz found for topic '{topic}'"}), 404

    if session_token:
        try:
            user = User.query.filter_by(session_token=session_token).first()
            if user:
                db.session.add(
                    QuizScore(user_id=user.id, topic=topic, score=result["score"], total_questions=result["total"])
                )
                db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Failed to save quiz score for session_token=%s", session_token)
            # Non-fatal — the user still gets their score, it just won't be recorded.

    return jsonify(result)
