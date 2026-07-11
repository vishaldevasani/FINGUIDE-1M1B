"""Serves the HTML pages: landing page, chat app, dashboard."""

from flask import Blueprint, render_template

page_bp = Blueprint("pages", __name__)


@page_bp.route("/")
def landing():
    return render_template("landing.html")


@page_bp.route("/app")
def chat_app():
    return render_template("chat.html")


@page_bp.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")
