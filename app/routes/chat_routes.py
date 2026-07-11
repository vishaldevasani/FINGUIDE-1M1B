"""
Chat API — the main conversational entry point.

POST /api/chat/message
    body: {
        "session_token": "abc123",
        "message": "How does UPI work?",
        "structured_data": { ... optional form fields ... }
    }
"""

import logging
import uuid

from flask import Blueprint, current_app, jsonify, request

from app import db
from app.agents.planner_agent import handle_message
from app.models.models import ChatMessage, User

logger = logging.getLogger(__name__)

chat_bp = Blueprint("chat", __name__)


def _get_or_create_user(session_token: str) -> User:
    user = User.query.filter_by(session_token=session_token).first()
    if user is None:
        user = User(session_token=session_token)
        db.session.add(user)
        db.session.commit()
    return user


@chat_bp.route("/message", methods=["POST"])
def send_message():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    session_token = payload.get("session_token") or str(uuid.uuid4())
    structured_data = payload.get("structured_data") or {}

    if not message:
        return jsonify({"error": "message field is required"}), 400

    max_length = current_app.config.get("MAX_MESSAGE_LENGTH", 2000)
    if len(message) > max_length:
        return jsonify({"error": f"message must be {max_length} characters or fewer"}), 400

    try:
        user = _get_or_create_user(session_token)
    except Exception:
        db.session.rollback()
        logger.exception("Failed to get/create user for session_token=%s", session_token)
        return jsonify({"error": "Could not start your session right now. Please try again."}), 500

    try:
        result = handle_message(message, structured_data)
        logger.debug("Chat result for session_token=%s: intent=%s", session_token, result.get("intent"))
    except Exception:
        logger.exception("handle_message failed for session_token=%s", session_token)
        return jsonify(
            {
                "session_token": session_token,
                "intent": "error",
                "reply": "Something went wrong on my end while preparing a response. Please try again.",
            }
        ), 200  # graceful in-chat error rather than a hard failure

    try:
        db.session.add(ChatMessage(user_id=user.id, role="user", intent=result["intent"], content=message))
        db.session.add(ChatMessage(user_id=user.id, role="assistant", intent=result["intent"], content=result["reply"]))
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Failed to persist chat history for session_token=%s", session_token)
        # Non-fatal — the user still gets their reply, it just won't be saved to history.

    return jsonify(
        {
            "session_token": session_token,
            "intent": result["intent"],
            "reply": result["reply"],
        }
    )


@chat_bp.route("/history/<session_token>", methods=["GET"])
def get_history(session_token: str):
    try:
        user = User.query.filter_by(session_token=session_token).first()
        if user is None:
            return jsonify({"messages": []})

        messages = (
            ChatMessage.query.filter_by(user_id=user.id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
    except Exception:
        logger.exception("Failed to load chat history for session_token=%s", session_token)
        return jsonify({"error": "Could not load your chat history right now."}), 500

    return jsonify(
        {
            "messages": [
                {"role": m.role, "content": m.content, "intent": m.intent, "created_at": m.created_at.isoformat()}
                for m in messages
            ]
        }
    )
