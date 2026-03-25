"""
Webhooks Routes - Email Tracking (Opens, Clicks, Bounces, Unsubscribes)
"""

from flask import Blueprint, request, jsonify, Response
from datetime import datetime
import json

from models import db, User, Campaign, Contact, EmailEvent

webhooks_bp = Blueprint('webhooks', __name__)


@webhooks_bp.route('/open/<tracking_id>')
def track_open(tracking_id):
    """Track email open via 1x1 pixel"""
    contact = Contact.query.filter_by(tracking_id=tracking_id).first()
    
    if contact:
        # Record open event
        event = EmailEvent(
            user_id=contact.campaign.user_id,
            campaign_id=contact.campaign_id,
            contact_id=contact.id,
            event_type='open',
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent', '')[:255]
        )
        db.session.add(event)
        
        # Update campaign stats
        campaign = contact.campaign
        campaign.open_count += 1
        db.session.commit()
    
    # Return 1x1 transparent GIF
    gif_base64 = 'R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'
    import base64
    gif_data = base64.b64decode(gif_base64)
    
    return Response(gif_data, mimetype='image/gif')


@webhooks_bp.route('/click/<tracking_id>')
def track_click(tracking_id):
    """Track click and redirect"""
    contact = Contact.query.filter_by(tracking_id=tracking_id).first()
    redirect_url = request.args.get('url', '/')
    
    if contact:
        # Record click event
        event = EmailEvent(
            user_id=contact.campaign.user_id,
            campaign_id=contact.campaign_id,
            contact_id=contact.id,
            event_type='click',
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent', '')[:255],
            link=redirect_url
        )
        db.session.add(event)
        
        # Update campaign stats
        campaign = contact.campaign
        campaign.click_count += 1
        db.session.commit()
    
    from flask import redirect
    return redirect(redirect_url)


@webhooks_bp.route('/unsubscribe/<tracking_id>')
def track_unsubscribe(tracking_id):
    """Handle unsubscribe"""
    contact = Contact.query.filter_by(tracking_id=tracking_id).first()
    
    if contact:
        # Record unsubscribe event
        event = EmailEvent(
            user_id=contact.campaign.user_id,
            campaign_id=contact.campaign_id,
            contact_id=contact.id,
            event_type='unsubscribe',
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent', '')[:255]
        )
        db.session.add(event)
        
        # Update campaign stats
        campaign = contact.campaign
        campaign.unsubscribe_count += 1
        db.session.commit()
        
        return '''
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; text-align: center; padding: 50px; background: #0d1117; color: #fff; }
                .container { max-width: 400px; margin: 0 auto; padding: 30px; background: #161b22; border-radius: 10px; }
                h1 { color: #8b5cf6; }
                p { color: #8b949e; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>✅ Unsubscribed</h1>
                <p>You have been successfully removed from our mailing list.</p>
            </div>
        </body>
        </html>
        '''
    
    return 'Invalid unsubscribe link', 404


@webhooks_bp.route('/events/<int:user_id>', methods=['POST'])
def brevo_webhook(user_id):
    """Handle Brevo webhook events"""
    try:
        data = request.json
        
        if not data:
            return jsonify({'error': 'No data'}), 400
        
        # Brevo sends different event types
        event_type = data.get('event', 'unknown')
        email = data.get('email', '')
        
        # Find campaign from tags or message-id
        campaign_id = None
        contact_id = None
        
        # Try to find by tags
        tags = data.get('tags', [])
        if tags:
            for tag in tags:
                if tag.startswith('campaign_'):
                    try:
                        campaign_id = int(tag.replace('campaign_', ''))
                    except:
                        pass
        
        # Find contact by email
        if email and campaign_id:
            contact = Contact.query.filter_by(email=email, campaign_id=campaign_id).first()
            if contact:
                contact_id = contact.id
        
        # Map Brevo events to our event types
        event_mapping = {
            'delivered': 'delivered',
            'opened': 'open',
            'click': 'click',
            'uniqueOpened': 'open',
            'unsubscribed': 'unsubscribe',
            'hardBounce': 'bounce',
            'softBounce': 'bounce',
            'blocked': 'bounce',
            'spam': 'bounce',
            'invalid': 'bounce'
        }
        
        mapped_type = event_mapping.get(event_type, event_type)
        
        # Determine bounce type
        bounce_type = None
        if event_type in ['hardBounce', 'blocked', 'spam', 'invalid']:
            bounce_type = 'hard'
        elif event_type == 'softBounce':
            bounce_type = 'soft'
        
        # Record event
        event = EmailEvent(
            user_id=user_id,
            campaign_id=campaign_id,
            contact_id=contact_id,
            event_type=mapped_type,
            ip_address=data.get('ip', request.remote_addr),
            link=data.get('link'),
            bounce_type=bounce_type,
            reason=data.get('reason', data.get('error', '')),
            raw_data=json.dumps(data)
        )
        db.session.add(event)
        
        # Update campaign stats
        if campaign_id:
            campaign = Campaign.query.get(campaign_id)
            if campaign:
                if mapped_type == 'open':
                    campaign.open_count += 1
                elif mapped_type == 'click':
                    campaign.click_count += 1
                elif mapped_type == 'unsubscribe':
                    campaign.unsubscribe_count += 1
                elif mapped_type == 'bounce':
                    campaign.bounce_count += 1
                    if bounce_type == 'hard':
                        campaign.hard_bounce_count += 1
                    else:
                        campaign.soft_bounce_count += 1
        
        db.session.commit()
        
        return jsonify({'success': True})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@webhooks_bp.route('/bounce', methods=['POST'])
def bounce_webhook():
    """Handle bounce webhook (generic)"""
    return brevo_webhook(request.json.get('user_id', 1))


@webhooks_bp.route('/test')
def test_webhook():
    """Test webhook endpoint"""
    return jsonify({
        'status': 'ok',
        'message': 'Webhook endpoint is working'
    })
