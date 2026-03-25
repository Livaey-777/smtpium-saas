"""
Admin Routes - Admin Dashboard for Monitoring All Users
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from sqlalchemy import func, desc

from models import db, User, Campaign, Template, Contact, EmailEvent, UserSettings

admin_bp = Blueprint('admin', __name__)


@admin_bp.before_request
def check_admin():
    """Check if user is admin"""
    if not current_user.is_authenticated or not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('auth.login'))


@admin_bp.route('/')
@login_required
def dashboard():
    """Admin dashboard"""
    # Date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=30)
    
    # User statistics
    total_users = User.query.filter_by(is_admin=False).count()
    new_users_today = User.query.filter(
        User.is_admin == False,
        User.created_at >= end_date - timedelta(days=1)
    ).count()
    
    active_users = User.query.filter(
        User.is_admin == False,
        User.last_login >= end_date - timedelta(days=7)
    ).count()
    
    # Campaign statistics
    total_campaigns = Campaign.query.count()
    campaigns_today = Campaign.query.filter(
        Campaign.created_at >= end_date - timedelta(days=1)
    ).count()
    
    # Email statistics
    total_emails = db.session.query(func.sum(Campaign.sent_count)).scalar() or 0
    emails_today = db.session.query(func.sum(Campaign.sent_count)).filter(
        Campaign.sent_at >= end_date - timedelta(days=1)
    ).scalar() or 0
    
    # Event statistics
    total_opens = db.session.query(func.sum(Campaign.open_count)).scalar() or 0
    total_clicks = db.session.query(func.sum(Campaign.click_count)).scalar() or 0
    total_bounces = db.session.query(func.sum(Campaign.bounce_count)).scalar() or 0
    total_unsubscribes = db.session.query(func.sum(Campaign.unsubscribe_count)).scalar() or 0
    
    # Rates
    open_rate = (total_opens / total_emails * 100) if total_emails > 0 else 0
    click_rate = (total_clicks / total_emails * 100) if total_emails > 0 else 0
    bounce_rate = (total_bounces / total_emails * 100) if total_emails > 0 else 0
    
    # Daily stats for charts
    daily_stats = []
    for i in range(14):
        day = end_date - timedelta(days=13-i)
        day_start = day.replace(hour=0, minute=0, second=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        
        new_users = User.query.filter(
            User.is_admin == False,
            User.created_at >= day_start,
            User.created_at <= day_end
        ).count()
        
        emails = db.session.query(func.sum(Campaign.sent_count)).filter(
            Campaign.sent_at >= day_start,
            Campaign.sent_at <= day_end
        ).scalar() or 0
        
        daily_stats.append({
            'date': day.strftime('%Y-%m-%d'),
            'label': day.strftime('%b %d'),
            'new_users': new_users,
            'emails': emails
        })
    
    # Recent users
    recent_users = User.query.filter_by(is_admin=False).order_by(
        User.created_at.desc()
    ).limit(10).all()
    
    # Recent campaigns
    recent_campaigns = Campaign.query.order_by(
        Campaign.created_at.desc()
    ).limit(10).all()
    
    # Top users by emails sent
    top_users = db.session.query(
        User,
        func.sum(Campaign.sent_count).label('total_sent')
    ).join(Campaign).filter(
        User.is_admin == False
    ).group_by(User.id).order_by(desc('total_sent')).limit(10).all()
    
    return render_template('admin_dashboard.html',
        total_users=total_users,
        new_users_today=new_users_today,
        active_users=active_users,
        total_campaigns=total_campaigns,
        campaigns_today=campaigns_today,
        total_emails=total_emails,
        emails_today=emails_today,
        total_opens=total_opens,
        total_clicks=total_clicks,
        total_bounces=total_bounces,
        total_unsubscribes=total_unsubscribes,
        open_rate=round(open_rate, 2),
        click_rate=round(click_rate, 2),
        bounce_rate=round(bounce_rate, 2),
        daily_stats=daily_stats,
        recent_users=recent_users,
        recent_campaigns=recent_campaigns,
        top_users=top_users
    )


@admin_bp.route('/users')
@login_required
def users():
    """List all users"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    users_pagination = User.query.filter_by(is_admin=False).order_by(
        User.created_at.desc()
    ).paginate(page=page, per_page=per_page)
    
    # Get stats for each user
    user_stats = {}
    for user in users_pagination.items:
        stats = {
            'campaigns': Campaign.query.filter_by(user_id=user.id).count(),
            'emails': db.session.query(func.sum(Campaign.sent_count)).filter(
                Campaign.user_id == user.id
            ).scalar() or 0,
            'templates': Template.query.filter_by(user_id=user.id).count()
        }
        user_stats[user.id] = stats
    
    return render_template('admin_users.html',
        users=users_pagination,
        user_stats=user_stats
    )


@admin_bp.route('/users/<int:user_id>')
@login_required
def user_detail(user_id):
    """User details"""
    user = User.query.get_or_404(user_id)
    
    if user.is_admin:
        flash('Cannot view admin account', 'error')
        return redirect(url_for('admin.users'))
    
    campaigns = Campaign.query.filter_by(user_id=user.id).order_by(
        Campaign.created_at.desc()
    ).all()
    
    templates = Template.query.filter_by(user_id=user.id).all()
    
    settings = UserSettings.query.filter_by(user_id=user.id).first()
    
    total_emails = db.session.query(func.sum(Campaign.sent_count)).filter(
        Campaign.user_id == user.id
    ).scalar() or 0
    
    return render_template('admin_user_detail.html',
        user=user,
        campaigns=campaigns,
        templates=templates,
        settings=settings,
        total_emails=total_emails
    )


@admin_bp.route('/campaigns')
@login_required
def campaigns():
    """List all campaigns"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    campaigns_pagination = Campaign.query.order_by(
        Campaign.created_at.desc()
    ).paginate(page=page, per_page=per_page)
    
    return render_template('admin_campaigns.html',
        campaigns=campaigns_pagination
    )


@admin_bp.route('/events')
@login_required
def events():
    """List all events"""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    events_pagination = EmailEvent.query.order_by(
        EmailEvent.timestamp.desc()
    ).paginate(page=page, per_page=per_page)
    
    return render_template('admin_events.html',
        events=events_pagination
    )


@admin_bp.route('/users/<int:user_id>/toggle-block', methods=['POST'])
@login_required
def toggle_block_user(user_id):
    """Block/Unblock user"""
    user = User.query.get_or_404(user_id)
    
    if user.is_admin:
        return jsonify({'success': False, 'message': 'Cannot block admin'})
    
    user.is_verified = not user.is_verified
    db.session.commit()
    
    status = 'unblocked' if user.is_verified else 'blocked'
    return jsonify({
        'success': True,
        'message': f'User {status}',
        'is_active': user.is_verified
    })


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    """Delete user and all their data"""
    user = User.query.get_or_404(user_id)
    
    if user.is_admin:
        flash('Cannot delete admin account', 'error')
        return redirect(url_for('admin.users'))
    
    # Delete all user data
    EmailEvent.query.filter_by(user_id=user.id).delete()
    Contact.query.filter(Contact.campaign_id.in_(
        db.session.query(Campaign.id).filter_by(user_id=user.id)
    )).delete(synchronize_session='fetch')
    Campaign.query.filter_by(user_id=user.id).delete()
    Template.query.filter_by(user_id=user.id).delete()
    UserSettings.query.filter_by(user_id=user.id).delete()
    
    db.session.delete(user)
    db.session.commit()
    
    flash('User and all data deleted', 'success')
    return redirect(url_for('admin.users'))
