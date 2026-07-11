"""
Database schema for FinGuide AI.

Deliberately kept in a single module — the schema is small enough
that splitting it across files would add navigation overhead without
any real benefit.
"""

from datetime import datetime

from app import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    session_token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(120), default="Guest")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    chats = db.relationship("ChatMessage", backref="user", lazy="dynamic")
    budgets = db.relationship("BudgetPlan", backref="user", lazy="dynamic")
    quiz_scores = db.relationship("QuizScore", backref="user", lazy="dynamic")


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role = db.Column(db.String(16), nullable=False)  # "user" | "assistant"
    intent = db.Column(db.String(32))                # e.g. "budget", "scam", "loan"
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class BudgetPlan(db.Model):
    __tablename__ = "budget_plans"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    monthly_income = db.Column(db.Float, nullable=False)
    fixed_expenses = db.Column(db.Float, default=0)
    variable_expenses = db.Column(db.Float, default=0)
    savings_target_pct = db.Column(db.Float, default=20)
    emergency_fund_months = db.Column(db.Float, default=0)
    recommended_allocation = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class QuizScore(db.Model):
    __tablename__ = "quiz_scores"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    topic = db.Column(db.String(64))
    score = db.Column(db.Integer)
    total_questions = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ExpenseEntry(db.Model):
    __tablename__ = "expense_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    category = db.Column(db.String(64), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    note = db.Column(db.String(255))
    spent_on = db.Column(db.Date, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class FinancialReport(db.Model):
    __tablename__ = "financial_reports"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    financial_health_score = db.Column(db.Float)
    savings_score = db.Column(db.Float)
    debt_ratio = db.Column(db.Float)
    report_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
