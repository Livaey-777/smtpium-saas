"""
Analytics Routes - Statistics and Tracking Dashboard
"""

from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from sqlalchemy import func

from models import db, Campaign, EmailEvent, Contact

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/')
@login_required
def index():
    """Analytics dashboard"""
    # Get date range (last 30 days)
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=30)
    
    # Overall statistics
    total_campaigns = Campaign.query.filter_by(user_id=current_user.id).count()
    total_emails = db.session.query(func.sum(Campaign.sent_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    total_opens = db.session.query(func.sum(Campaign.open_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    total_clicks = db.session.query(func.sum(Campaign.click_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    total_bounces = db.session.query(func.sum(Campaign.bounce_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    total_unsubscribes = db.session.query(func.sum(Campaign.unsubscribe_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    # Calculate rates
    open_rate = (total_opens / total_emails * 100) if total_emails > 0 else 0
    click_rate = (total_clicks / total_emails * 100) if total_emails > 0 else 0
    bounce_rate = (total_bounces / total_emails * 100) if total_emails > 0 else 0
    unsubscribe_rate = (total_unsubscribes / total_emails * 100) if total_emails > 0 else 0
    
    # Hard vs Soft bounces
    hard_bounces = db.session.query(func.sum(Campaign.hard_bounce_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    soft_bounces = db.session.query(func.sum(Campaign.soft_bounce_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    # Daily stats for charts (last 14 days)
    daily_stats = []
    for i in range(14):
        day = end_date - timedelta(days=13-i)
        day_start = day.replace(hour=0, minute=0, second=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        
        opens = EmailEvent.query.filter(
            EmailEvent.user_id == current_user.id,
            EmailEvent.event_type == 'open',
            EmailEvent.timestamp >= day_start,
            EmailEvent.timestamp <= day_end
        ).count()
        
        clicks = EmailEvent.query.filter(
            EmailEvent.user_id == current_user.id,
            EmailEvent.event_type == 'click',
            EmailEvent.timestamp >= day_start,
            EmailEvent.timestamp <= day_end
        ).count()
        
        bounces = EmailEvent.query.filter(
            EmailEvent.user_id == current_user.id,
            EmailEvent.event_type == 'bounce',
            EmailEvent.timestamp >= day_start,
            EmailEvent.timestamp <= day_end
        ).count()
        
        daily_stats.append({
            'date': day.strftime('%Y-%m-%d'),
            'label': day.strftime('%b %d'),
            'opens': opens,
            'clicks': clicks,
            'bounces': bounces
        })
    
    # Recent events
    recent_events = EmailEvent.query.filter_by(user_id=current_user.id).order_by(
        EmailEvent.timestamp.desc()
    ).limit(50).all()
    
    # Top campaigns
    top_campaigns = Campaign.query.filter_by(user_id=current_user.id).order_by(
        Campaign.sent_count.desc()
    ).limit(5).all()
    
    return render_template('analytics.html',
        total_campaigns=total_campaigns,
        total_emails=total_emails,
        total_opens=total_opens,
        total_clicks=total_clicks,
        total_bounces=total_bounces,
        total_unsubscribes=total_unsubscribes,
        open_rate=round(open_rate, 2),
        click_rate=round(click_rate, 2),
        bounce_rate=round(bounce_rate, 2),
        unsubscribe_rate=round(unsubscribe_rate, 2),
        hard_bounces=hard_bounces,
        soft_bounces=soft_bounces,
        daily_stats=daily_stats,
        recent_events=recent_events,
        top_campaigns=top_campaigns
    )


@analytics_bp.route('/campaign/<int:campaign_id>')
@login_required
def campaign_stats(campaign_id):
    """Campaign specific analytics"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.user_id != current_user.id and not current_user.is_admin:
        return {'error': 'Access denied'}, 403
    
    # Get events for this campaign
    opens = EmailEvent.query.filter_by(campaign_id=campaign.id, event_type='open').all()
    clicks = EmailEvent.query.filter_by(campaign_id=campaign.id, event_type='click').all()
    bounces = EmailEvent.query.filter_by(campaign_id=campaign.id, event_type='bounce').all()
    unsubscribes = EmailEvent.query.filter_by(campaign_id=campaign.id, event_type='unsubscribe').all()
    
    # Calculate rates
    open_rate = (campaign.open_count / campaign.sent_count * 100) if campaign.sent_count > 0 else 0
    click_rate = (campaign.click_count / campaign.sent_count * 100) if campaign.sent_count > 0 else 0
    bounce_rate = (campaign.bounce_count / campaign.sent_count * 100) if campaign.sent_count > 0 else 0
    
    return render_template('campaign_analytics.html',
        campaign=campaign,
        opens=opens,
        clicks=clicks,
        bounces=bounces,
        unsubscribes=unsubscribes,
        open_rate=round(open_rate, 2),
        click_rate=round(click_rate, 2),
        bounce_rate=round(bounce_rate, 2)
    )


@analytics_bp.route('/api/stats')
@login_required
def api_stats():
    """API endpoint for dashboard stats"""
    total_emails = db.session.query(func.sum(Campaign.sent_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    total_opens = db.session.query(func.sum(Campaign.open_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    total_clicks = db.session.query(func.sum(Campaign.click_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    total_bounces = db.session.query(func.sum(Campaign.bounce_count)).filter(
        Campaign.user_id == current_user.id
    ).scalar() or 0
    
    return jsonify({
        'total_emails': total_emails,
        'total_opens': total_opens,
        'total_clicks': total_clicks,
        'total_bounces': total_bounces
    })
