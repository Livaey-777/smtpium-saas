"""
SMTPIUM SAAS - Main Application
Multi-Tenant Email Marketing Platform
"""

import os
from flask import Flask, render_template, redirect, url_for, session
from flask_login import LoginManager, current_user
from werkzeug.security import generate_password_hash
from datetime import timedelta

# Import models
from models import db, User, init_db

# Create app
app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'smtpium-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///smtpium.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

# Initialize database
db.init_app(app)

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please login to access this page.'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Register blueprints
from routes.auth import auth_bp
from routes.campaigns import campaigns_bp
from routes.templates import templates_bp
from routes.analytics import analytics_bp
from routes.settings import settings_bp
from routes.webhooks import webhooks_bp
from routes.admin import admin_bp

app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(campaigns_bp, url_prefix='/campaigns')
app.register_blueprint(templates_bp, url_prefix='/templates')
app.register_blueprint(analytics_bp, url_prefix='/analytics')
app.register_blueprint(settings_bp, url_prefix='/settings')
app.register_blueprint(webhooks_bp, url_prefix='/webhook')
app.register_blueprint(admin_bp, url_prefix='/admin')

# Main routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('auth.login'))

@app.route('/dashboard')
def dashboard():
    if not current_user.is_authenticated:
        return redirect(url_for('auth.login'))
    
    # Get user statistics
    from models import Campaign, Template, Contact, EmailEvent
    
    total_campaigns = Campaign.query.filter_by(user_id=current_user.id).count()
    sent_campaigns = Campaign.query.filter_by(user_id=current_user.id, status='sent').count()
    total_templates = Template.query.filter_by(user_id=current_user.id).count()
    
    # Recent campaigns
    recent_campaigns = Campaign.query.filter_by(user_id=current_user.id).order_by(Campaign.created_at.desc()).limit(5).all()
    
    # Statistics
    total_sent = db.session.query(db.func.sum(Campaign.sent_count)).filter(Campaign.user_id == current_user.id).scalar() or 0
    total_opens = db.session.query(db.func.sum(Campaign.open_count)).filter(Campaign.user_id == current_user.id).scalar() or 0
    total_clicks = db.session.query(db.func.sum(Campaign.click_count)).filter(Campaign.user_id == current_user.id).scalar() or 0
    total_bounces = db.session.query(db.func.sum(Campaign.bounce_count)).filter(Campaign.user_id == current_user.id).scalar() or 0
    
    # Check if user has settings configured
    has_settings = current_user.settings is not None and current_user.settings.brevo_api_key
    
    return render_template('dashboard.html',
        total_campaigns=total_campaigns,
        sent_campaigns=sent_campaigns,
        total_templates=total_templates,
        recent_campaigns=recent_campaigns,
        total_sent=total_sent,
        total_opens=total_opens,
        total_clicks=total_clicks,
        total_bounces=total_bounces,
        has_settings=has_settings
    )

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

# Create database tables
with app.app_context():
    db.create_all()
    
    # Create admin user if not exists
    admin = User.query.filter_by(is_admin=True).first()
    if not admin:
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

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
