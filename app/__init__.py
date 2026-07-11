"""
Application factory for FinGuide AI.

Keeping construction in a factory (rather than a bare module-level
`app = Flask(__name__)`) is what lets us spin up a clean instance per
test case and swap configs between dev / production without touching
the rest of the codebase.
"""

import logging
import os

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

from config import config_map

db = SQLAlchemy()


def create_app(env: str = None) -> Flask:
    env = env or os.getenv("FLASK_ENV", "development")

    app = Flask(__name__, static_folder="../static", template_folder="../templates")
    app.config.from_object(config_map.get(env, config_map["default"]))

    _configure_logging(app)

    db.init_app(app)
    origins = app.config.get("CORS_ORIGINS", "*")
    if origins != "*":
        origins = [o.strip() for o in origins.split(",") if o.strip()]
    CORS(app, resources={r"/api/*": {"origins": origins}})

    _register_blueprints(app)
    _register_error_handlers(app)

    with app.app_context():
        try:
            db.create_all()
        except Exception:
            app.logger.exception("Database initialisation failed — check DATABASE_URL.")
            raise

    return app


def _configure_logging(app: Flask) -> None:
    level = logging.DEBUG if app.config["DEBUG"] else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    app.logger.setLevel(level)


def _register_error_handlers(app: Flask) -> None:
    """
    Ensure every failure returns something usable instead of Flask's
    default HTML error page — JSON for API routes, a friendly page
    everywhere else.
    """

    def _wants_json() -> bool:
        return request.path.startswith("/api/")

    @app.errorhandler(404)
    def handle_404(err):
        if _wants_json():
            return jsonify({"error": "Not found"}), 404
        return render_template("landing.html"), 404

    @app.errorhandler(400)
    def handle_400(err):
        if _wants_json():
            return jsonify({"error": "Bad request"}), 400
        return jsonify({"error": "Bad request"}), 400

    @app.errorhandler(500)
    def handle_500(err):
        app.logger.exception("Unhandled 500 error")
        if _wants_json():
            return jsonify({"error": "Something went wrong on our end. Please try again."}), 500
        return jsonify({"error": "Something went wrong on our end. Please try again."}), 500

    @app.errorhandler(Exception)
    def handle_uncaught(err):
        app.logger.exception("Unhandled exception")
        if _wants_json():
            return jsonify({"error": "Something went wrong on our end. Please try again."}), 500
        raise err


def _register_blueprints(app: Flask) -> None:
    from app.routes.chat_routes import chat_bp
    from app.routes.budget_routes import budget_bp
    from app.routes.scam_routes import scam_bp
    from app.routes.scheme_routes import scheme_bp
    from app.routes.dashboard_routes import dashboard_bp
    from app.routes.page_routes import page_bp
    from app.routes.quiz_routes import quiz_bp
    from app.routes.tools_routes import tools_bp

    app.register_blueprint(page_bp)
    app.register_blueprint(chat_bp, url_prefix="/api/chat")
    app.register_blueprint(budget_bp, url_prefix="/api/budget")
    app.register_blueprint(scam_bp, url_prefix="/api/scam")
    app.register_blueprint(scheme_bp, url_prefix="/api/schemes")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
    app.register_blueprint(quiz_bp, url_prefix="/api/quiz")
    app.register_blueprint(tools_bp, url_prefix="/api/tools")
