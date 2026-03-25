"""
User Settings Routes - Brevo API/SMTP Configuration
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from datetime import datetime
import requests

from models import db, UserSettings

settings_bp = Blueprint('settings', __name__)


@settings_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    # Get or create user settings
    settings = current_user.settings
    if not settings:
        settings = UserSettings(user_id=current_user.id)
        db.session.add(settings)
        db.session.commit()
    
    if request.method == 'POST':
        # Get form data
        use_api = request.form.get('method') == 'api'
        
        # API settings
        brevo_api_key = request.form.get('brevo_api_key', '').strip()
        
        # SMTP settings
        smtp_host = request.form.get('smtp_host', '').strip()
        smtp_port = request.form.get('smtp_port', '587').strip()
        smtp_user = request.form.get('smtp_user', '').strip()
        smtp_pass = request.form.get('smtp_pass', '').strip()
        
        # Sender info
        sender_email = request.form.get('sender_email', '').strip()
        sender_name = request.form.get('sender_name', '').strip()
        
        # Validation
        errors = []
        
        if use_api:
            if not brevo_api_key:
                errors.append('Brevo API key is required')
        else:
            if not smtp_host:
                errors.append('SMTP host is required')
            if not smtp_user:
                errors.append('SMTP username is required')
            if not smtp_pass:
                errors.append('SMTP password is required')
        
        if not sender_email:
            errors.append('Sender email is required')
        if not sender_name:
            errors.append('Sender name is required')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('settings.html', settings=settings)
        
        # Update settings
        settings.use_api = use_api
        settings.brevo_api_key = brevo_api_key if use_api else None
        settings.smtp_host = smtp_host if not use_api else None
        settings.smtp_port = int(smtp_port) if smtp_port and not use_api else None
        settings.smtp_user = smtp_user if not use_api else None
        settings.smtp_pass = smtp_pass if not use_api else None
        settings.sender_email = sender_email
        settings.sender_name = sender_name
        settings.updated_at = datetime.utcnow()
        
        db.session.commit()
        flash('Settings saved successfully!', 'success')
        return redirect(url_for('settings.index'))
    
    # Get webhook URL for user
    webhook_base = request.host_url.rstrip('/')
    webhook_url = f"{webhook_base}/webhook/events/{current_user.id}"
    
    return render_template('settings.html', settings=settings, webhook_url=webhook_url)


@settings_bp.route('/test', methods=['POST'])
@login_required
def test_connection():
    """Test Brevo API or SMTP connection"""
    settings = current_user.settings
    
    if not settings:
        return jsonify({'success': False, 'message': 'Settings not configured'})
    
    if settings.use_api:
        # Test Brevo API
        if not settings.brevo_api_key:
            return jsonify({'success': False, 'message': 'API key not configured'})
        
        try:
            response = requests.get(
                'https://api.brevo.com/v3/account',
                headers={
                    'api-key': settings.brevo_api_key,
                    'accept': 'application/json'
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return jsonify({
                    'success': True,
                    'message': f"Connected successfully! Account: {data.get('email', 'Unknown')}"
                })
            else:
                return jsonify({
                    'success': False,
                    'message': f"API Error: {response.status_code}"
                })
        except Exception as e:
            return jsonify({'success': False, 'message': f'Connection failed: {str(e)}'})
    
    else:
        # Test SMTP connection
        import smtplib
        
        if not all([settings.smtp_host, settings.smtp_user, settings.smtp_pass]):
            return jsonify({'success': False, 'message': 'SMTP settings incomplete'})
        
        try:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port or 587)
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_pass)
            server.quit()
            
            return jsonify({'success': True, 'message': 'SMTP connection successful!'})
        except Exception as e:
            return jsonify({'success': False, 'message': f'SMTP connection failed: {str(e)}'})


@settings_bp.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    """Account settings"""
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_profile':
            username = request.form.get('username', '').strip()
            
            if not username:
                flash('Username is required', 'error')
                return redirect(url_for('settings.account'))
            
            # Check if username is taken
            existing = User.query.filter(
                User.username == username,
                User.id != current_user.id
            ).first()
            
            if existing:
                flash('Username already taken', 'error')
                return redirect(url_for('settings.account'))
            
            current_user.username = username
            db.session.commit()
            flash('Profile updated successfully!', 'success')
        
        elif action == 'change_password':
            current_password = request.form.get('current_password', '')
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')
            
            from werkzeug.security import check_password_hash
            
            if not check_password_hash(current_user.password_hash, current_password):
                flash('Current password is incorrect', 'error')
                return redirect(url_for('settings.account'))
            
            if new_password != confirm_password:
                flash('New passwords do not match', 'error')
                return redirect(url_for('settings.account'))
            
            if len(new_password) < 6:
                flash('Password must be at least 6 characters', 'error')
                return redirect(url_for('settings.account'))
            
            current_user.password_hash = generate_password_hash(new_password)
            db.session.commit()
            flash('Password changed successfully!', 'success')
        
        return redirect(url_for('settings.account'))
    
    return render_template('account.html')
