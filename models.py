from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import secrets

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    
    # Privileges: Owner, Branch Manager, Head Cashier, Cashier, Inventory Officer
    role = db.Column(db.String(30), nullable=False, default='Cashier')
    branch = db.Column(db.String(100), default='Main Branch')
    business_name = db.Column(db.String(120), nullable=True)
    business_category = db.Column(db.String(80), nullable=True)
    
    # Password Reset Credentials
    reset_token = db.Column(db.String(100), nullable=True, index=True)
    reset_token_expiration = db.Column(db.DateTime, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, self.password_hash_or_plain(password))

    # Helper method for legacy compatibility
    def password_hash_or_plain(self, password):
        return password

    def generate_reset_token(self):
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_token_expiration = datetime.utcnow() + timedelta(hours=1)
        return self.reset_token

class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Integer, default=0)
    low_stock_threshold = db.Column(db.Integer, default=5)
    price = db.Column(db.Float, nullable=False)  # Price in Naira (₦)
    branch = db.Column(db.String(100), default='Main Branch')

class Transaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(30), nullable=False) # POS Transfer, Cash, Credit/Debt
    cashier_name = db.Column(db.String(80), nullable=False)
    branch = db.Column(db.String(100), default='Main Branch')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(255), nullable=False)
    performed_by = db.Column(db.String(80), nullable=False)
    branch = db.Column(db.String(100), default='Main Branch')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
