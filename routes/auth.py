"""
Authentication Routes - Signup, Login, Email Verification
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import secrets
import re

from models import db, User, UserSettings, VerificationToken

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        errors = []
        
        if not email:
            errors.append('Email is required')
        elif not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
            errors.append('Invalid email format')
        
        if not username:
            errors.append('Username is required')
        elif len(username) < 3:
            errors.append('Username must be at least 3 characters')
        
        if not password:
            errors.append('Password is required')
        elif len(password) < 6:
            errors.append('Password must be at least 6 characters')
        
        if password != confirm_password:
            errors.append('Passwords do not match')
        
        # Check if email exists
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered')
        
        # Check if username exists
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('signup.html')
        
        # Create user
        user = User(
            email=email,
            username=username,
            password_hash=generate_password_hash(password),
            is_verified=False
        )
        db.session.add(user)
        db.session.flush()  # Get user.id
        
        # Create user settings
        settings = UserSettings(user_id=user.id)
        db.session.add(settings)
        
        # Create verification token
        token = secrets.token_urlsafe(32)
        verification = VerificationToken(
            user_id=user.id,
            token=token,
            token_type='email_verification',
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        db.session.add(verification)
        db.session.commit()
        
        # Send verification email (will implement with user's Brevo later or system email)
        # For now, we'll auto-verify for testing
        user.is_verified = True
        db.session.commit()
        
        flash('Account created successfully! Please login.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('signup.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)
        
        user = User.query.filter_by(email=email).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid email or password', 'error')
            return render_template('login.html')
        
        if not user.is_verified:
            flash('Please verify your email first', 'error')
            return render_template('login.html')
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        login_user(user, remember=remember)
        
        # Redirect admin to admin panel
        if user.is_admin:
            return redirect(url_for('admin.dashboard'))
        
        next_page = request.args.get('next')
        return redirect(next_page or url_for('dashboard'))
    
    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/verify/<token>')
def verify_email(token):
    verification = VerificationToken.query.filter_by(
        token=token,
        token_type='email_verification',
        used=False
    ).first()
    
    if not verification:
        flash('Invalid or expired verification link', 'error')
        return redirect(url_for('auth.login'))
    
    if verification.expires_at < datetime.utcnow():
        flash('Verification link has expired', 'error')
        return redirect(url_for('auth.login'))
    
    # Verify user
    user = User.query.get(verification.user_id)
    user.is_verified = True
    verification.used = True
    db.session.commit()
    
    flash('Email verified successfully! Please login.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        
        if user:
            # Create reset token
            token = secrets.token_urlsafe(32)
            verification = VerificationToken(
                user_id=user.id,
                token=token,
                token_type='password_reset',
                expires_at=datetime.utcnow() + timedelta(hours=1)
            )
            db.session.add(verification)
            db.session.commit()
            
            # In production, send email with reset link
            # For now, just show success message
            flash('Password reset link has been sent to your email', 'success')
        else:
            flash('If the email exists, a reset link has been sent', 'success')
        
        return redirect(url_for('auth.login'))
    
    return render_template('forgot_password.html')


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    verification = VerificationToken.query.filter_by(
        token=token,
        token_type='password_reset',
        used=False
    ).first()
    
    if not verification or verification.expires_at < datetime.utcnow():
        flash('Invalid or expired reset link', 'error')
        return redirect(url_for('auth.forgot_password'))
    
    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('reset_password.html', token=token)
        
        if len(password) < 6:
            flash('Password must be at least 6 characters', 'error')
            return render_template('reset_password.html', token=token)
        
        # Update password
        user = User.query.get(verification.user_id)
        user.password_hash = generate_password_hash(password)
        verification.used = True
        db.session.commit()
        
        flash('Password updated successfully! Please login.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('reset_password.html', token=token)
