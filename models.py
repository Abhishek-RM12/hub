from flask_sqlalchemy import SQLAlchemy # type: ignore
from flask_login import UserMixin # type: ignore
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='Public')  # 'Official' or 'Public'
    opt_in_email = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime, nullable=True)  # ✅ Added field for tracking last login

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), nullable=False, default='INFO')  # CRITICAL, ADVISORY, INFO
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
