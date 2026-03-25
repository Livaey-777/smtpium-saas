"""
SMTPIUM SAAS - Database Models
Multi-Tenant Architecture with user_id isolation
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """User Model - Each user is independent"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Email verification
    is_verified = db.Column(db.Boolean, default=False)
    verification_token = db.Column(db.String(100), nullable=True)
    
    # Admin flag
    is_admin = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    settings = db.relationship('UserSettings', backref='user', uselist=False, lazy=True)
    campaigns = db.relationship('Campaign', backref='user', lazy=True)
    templates = db.relationship('Template', backref='user', lazy=True)
    
    def __repr__(self):
        return f'<User {self.email}>'


class UserSettings(db.Model):
    """User Settings - Brevo API/SMTP configuration per user"""
    __tablename__ = 'user_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Brevo API (Recommended)
    brevo_api_key = db.Column(db.String(255), nullable=True)
    
    # SMTP Settings (Alternative)
    smtp_host = db.Column(db.String(100), nullable=True)
    smtp_port = db.Column(db.Integer, nullable=True)
    smtp_user = db.Column(db.String(100), nullable=True)
    smtp_pass = db.Column(db.String(255), nullable=True)
    
    # Sender Info
    sender_email = db.Column(db.String(120), nullable=True)
    sender_name = db.Column(db.String(100), nullable=True)
    
    # Method preference
    use_api = db.Column(db.Boolean, default=True)  # True = API, False = SMTP
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<UserSettings for User {self.user_id}>'


class Campaign(db.Model):
    """Campaign Model - Each campaign belongs to a user"""
    __tablename__ = 'campaigns'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    name = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(200), nullable=False)  # Selected subject
    body = db.Column(db.Text, nullable=False)  # Selected body
    
    # Original subjects and bodies (for reference)
    all_subjects = db.Column(db.Text, nullable=True)  # JSON array of 3 subjects
    all_bodies = db.Column(db.Text, nullable=True)  # JSON array of 3 bodies
    
    # Status
    status = db.Column(db.String(20), default='draft')  # draft/sending/sent/failed
    
    # Statistics
    total_emails = db.Column(db.Integer, default=0)
    sent_count = db.Column(db.Integer, default=0)
    open_count = db.Column(db.Integer, default=0)
    click_count = db.Column(db.Integer, default=0)
    unsubscribe_count = db.Column(db.Integer, default=0)
    bounce_count = db.Column(db.Integer, default=0)
    hard_bounce_count = db.Column(db.Integer, default=0)
    soft_bounce_count = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    contacts = db.relationship('Contact', backref='campaign', lazy=True)
    events = db.relationship('EmailEvent', backref='campaign', lazy=True)
    
    def __repr__(self):
        return f'<Campaign {self.name}>'


class Template(db.Model):
    """Template Model - Reusable email templates per user"""
    __tablename__ = 'templates'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    name = db.Column(db.String(100), nullable=False)
    
    # Multiple subjects (3 subjects separated by newlines)
    subjects = db.Column(db.Text, nullable=False)
    
    # Multiple bodies (3 bodies separated by ===BODY===)
    bodies = db.Column(db.Text, nullable=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_subjects_list(self):
        """Return list of subjects"""
        return [s.strip() for s in self.subjects.split('\n') if s.strip()]
    
    def get_bodies_list(self):
        """Return list of bodies"""
        return [b.strip() for b in self.bodies.split('===BODY===') if b.strip()]
    
    def __repr__(self):
        return f'<Template {self.name}>'


class Contact(db.Model):
    """Contact Model - Email contacts per campaign"""
    __tablename__ = 'contacts'
    
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=False)
    
    email = db.Column(db.String(120), nullable=False)
    name = db.Column(db.String(100), nullable=True)
    
    # Status
    status = db.Column(db.String(20), default='pending')  # pending/sent/failed
    
    # Tracking ID (unique per contact for tracking)
    tracking_id = db.Column(db.String(50), unique=True, nullable=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    events = db.relationship('EmailEvent', backref='contact', lazy=True)
    
    def __repr__(self):
        return f'<Contact {self.email}>'


class EmailEvent(db.Model):
    """Email Event Model - Tracking events (opens, clicks, bounces, etc.)"""
    __tablename__ = 'email_events'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=False)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id'), nullable=True)
    
    # Event type
    event_type = db.Column(db.String(20), nullable=False)  # open/click/unsubscribe/bounce/delivered
    
    # Event details
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    link = db.Column(db.String(500), nullable=True)  # For click events
    bounce_type = db.Column(db.String(20), nullable=True)  # hard/soft for bounce events
    reason = db.Column(db.String(255), nullable=True)  # Bounce reason
    
    # Raw event data
    raw_data = db.Column(db.Text, nullable=True)  # JSON of full webhook payload
    
    # Timestamp
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<EmailEvent {self.event_type}>'


class VerificationToken(db.Model):
    """Verification Token for email verification"""
    __tablename__ = 'verification_tokens'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    token = db.Column(db.String(100), unique=True, nullable=False)
    token_type = db.Column(db.String(20), nullable=False)  # email_verification/password_reset
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    used = db.Column(db.Boolean, default=False)
    
    def __repr__(self):
        return f'<VerificationToken {self.token_type}>'


def init_db(app):
    """Initialize database"""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        
        # Create admin user if not exists
        from models import User, UserSettings
        admin = User.query.filter_by(is_admin=True).first()
        if not admin:
            from werkzeug.security import generate_password_hash
            import secrets
            
            admin = User(
                email='admin@smtpium.com',
                username='admin',
                password_hash=generate_password_hash('admin123'),
                is_verified=True,
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin user created: admin@smtpium.com / admin123")
