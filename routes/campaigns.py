"""
Campaign Routes - Create, Send, Manage Campaigns
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime
import random
import uuid
import csv
import io
import requests

from models import db, Campaign, Template, Contact, EmailEvent, UserSettings

campaigns_bp = Blueprint('campaigns', __name__)


@campaigns_bp.route('/')
@login_required
def index():
    """List all campaigns"""
    campaigns = Campaign.query.filter_by(user_id=current_user.id).order_by(Campaign.created_at.desc()).all()
    return render_template('campaigns.html', campaigns=campaigns)


@campaigns_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    """Create new campaign"""
    templates = Template.query.filter_by(user_id=current_user.id).order_by(Template.created_at.desc()).all()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        template_id = request.form.get('template_id')
        custom_subjects = request.form.get('subjects', '').strip()
        custom_bodies = request.form.get('bodies', '').strip()
        
        # Validation
        errors = []
        if not name:
            errors.append('Campaign name is required')
        
        subjects = []
        bodies = []
        
        if template_id:
            template = Template.query.get(template_id)
            if template and template.user_id == current_user.id:
                subjects = template.get_subjects_list()
                bodies = template.get_bodies_list()
            else:
                errors.append('Invalid template')
        else:
            if custom_subjects:
                subjects = [s.strip() for s in custom_subjects.split('\n') if s.strip()]
            if custom_bodies:
                bodies = [b.strip() for b in custom_bodies.split('===BODY===') if b.strip()]
        
        if not subjects:
            errors.append('At least one subject is required')
        if not bodies:
            errors.append('At least one body is required')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('campaign_new.html', templates=templates)
        
        # Select random subject and body
        selected_subject = random.choice(subjects)
        selected_body = random.choice(bodies)
        
        # Create campaign
        campaign = Campaign(
            user_id=current_user.id,
            name=name,
            subject=selected_subject,
            body=selected_body,
            all_subjects='\n'.join(subjects),
            all_bodies='===BODY==='.join(bodies),
            status='draft'
        )
        db.session.add(campaign)
        db.session.commit()
        
        flash('Campaign created! Add contacts to start sending.', 'success')
        return redirect(url_for('campaigns.detail', campaign_id=campaign.id))
    
    return render_template('campaign_new.html', templates=templates)


@campaigns_bp.route('/<int:campaign_id>')
@login_required
def detail(campaign_id):
    """Campaign details"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.user_id != current_user.id and not current_user.is_admin:
        flash('Access denied', 'error')
        return redirect(url_for('campaigns.index'))
    
    contacts = Contact.query.filter_by(campaign_id=campaign.id).order_by(Contact.created_at).all()
    
    return render_template('campaign_detail.html', campaign=campaign, contacts=contacts)


@campaigns_bp.route('/<int:campaign_id>/add-contacts', methods=['POST'])
@login_required
def add_contacts(campaign_id):
    """Add contacts to campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.user_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('campaigns.index'))
    
    contacts_text = request.form.get('contacts', '').strip()
    csv_file = request.files.get('csv_file')
    
    contacts_added = 0
    
    # Process text contacts
    if contacts_text:
        lines = contacts_text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            parts = line.split(',')
            email = parts[0].strip().lower()
            name = parts[1].strip() if len(parts) > 1 else ''
            
            if email and '@' in email:
                contact = Contact(
                    campaign_id=campaign.id,
                    email=email,
                    name=name,
                    tracking_id=str(uuid.uuid4())
                )
                db.session.add(contact)
                contacts_added += 1
    
    # Process CSV file
    if csv_file and csv_file.filename:
        try:
            stream = io.StringIO(csv_file.stream.read().decode("UTF8"), newline=None)
            csv_reader = csv.DictReader(stream)
            
            for row in csv_reader:
                email = row.get('email', '').strip().lower()
                name = row.get('name', '').strip()
                
                if email and '@' in email:
                    contact = Contact(
                        campaign_id=campaign.id,
                        email=email,
                        name=name,
                        tracking_id=str(uuid.uuid4())
                    )
                    db.session.add(contact)
                    contacts_added += 1
        except Exception as e:
            flash(f'Error reading CSV: {str(e)}', 'error')
    
    db.session.commit()
    
    # Update campaign total
    campaign.total_emails = Contact.query.filter_by(campaign_id=campaign.id).count()
    db.session.commit()
    
    flash(f'{contacts_added} contacts added!', 'success')
    return redirect(url_for('campaigns.detail', campaign_id=campaign.id))


@campaigns_bp.route('/<int:campaign_id>/send', methods=['POST'])
@login_required
def send(campaign_id):
    """Send campaign emails"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    if campaign.status == 'sending':
        return jsonify({'success': False, 'message': 'Campaign is already sending'})
    
    # Check settings
    settings = current_user.settings
    if not settings or not settings.sender_email:
        return jsonify({'success': False, 'message': 'Please configure your settings first'})
    
    # Get pending contacts
    contacts = Contact.query.filter_by(campaign_id=campaign.id, status='pending').all()
    
    if not contacts:
        return jsonify({'success': False, 'message': 'No contacts to send'})
    
    # Update status
    campaign.status = 'sending'
    db.session.commit()
    
    sent_count = 0
    failed_count = 0
    
    # Prepare tracking URLs
    base_url = request.host_url.rstrip('/')
    
    for contact in contacts:
        try:
            # Add tracking pixel and links
            body = campaign.body
            
            # Add tracking pixel
            tracking_pixel = f'<img src="{base_url}/webhook/open/{contact.tracking_id}" width="1" height="1" style="display:none">'
            body = body.replace('</body>', f'{tracking_pixel}</body>')
            
            # Add unsubscribe link
            unsubscribe_url = f"{base_url}/webhook/unsubscribe/{contact.tracking_id}"
            body = body.replace('{{unsubscribe_url}}', unsubscribe_url)
            body = body.replace('[unsubscribe_url]', unsubscribe_url)
            
            # Send email via Brevo API
            if settings.use_api and settings.brevo_api_key:
                response = requests.post(
                    'https://api.brevo.com/v3/smtp/email',
                    headers={
                        'api-key': settings.brevo_api_key,
                        'content-type': 'application/json'
                    },
                    json={
                        'sender': {
                            'name': settings.sender_name,
                            'email': settings.sender_email
                        },
                        'to': [{'email': contact.email, 'name': contact.name}],
                        'subject': campaign.subject,
                        'htmlContent': body,
                        'tags': [f'campaign_{campaign.id}']
                    },
                    timeout=30
                )
                
                if response.status_code in [200, 201]:
                    contact.status = 'sent'
                    contact.sent_at = datetime.utcnow()
                    sent_count += 1
                else:
                    contact.status = 'failed'
                    failed_count += 1
            
            else:
                # SMTP sending (fallback)
                import smtplib
                from email.mime.multipart import MIMEMultipart
                from email.mime.text import MIMEText
                
                msg = MIMEMultipart('alternative')
                msg['Subject'] = campaign.subject
                msg['From'] = f"{settings.sender_name} <{settings.sender_email}>"
                msg['To'] = contact.email
                
                msg.attach(MIMEText(body, 'html'))
                
                server = smtplib.SMTP(settings.smtp_host, settings.smtp_port or 587)
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_pass)
                server.sendmail(settings.sender_email, contact.email, msg.as_string())
                server.quit()
                
                contact.status = 'sent'
                contact.sent_at = datetime.utcnow()
                sent_count += 1
        
        except Exception as e:
            contact.status = 'failed'
            failed_count += 1
        
        db.session.commit()
    
    # Update campaign
    campaign.sent_count = Contact.query.filter_by(campaign_id=campaign.id, status='sent').count()
    campaign.status = 'sent'
    campaign.sent_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Campaign sent! {sent_count} emails sent, {failed_count} failed',
        'sent': sent_count,
        'failed': failed_count
    })


@campaigns_bp.route('/<int:campaign_id>/delete', methods=['POST'])
@login_required
def delete(campaign_id):
    """Delete campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.user_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('campaigns.index'))
    
    # Delete contacts and events first
    Contact.query.filter_by(campaign_id=campaign.id).delete()
    EmailEvent.query.filter_by(campaign_id=campaign.id).delete()
    
    db.session.delete(campaign)
    db.session.commit()
    
    flash('Campaign deleted', 'success')
    return redirect(url_for('campaigns.index'))


@campaigns_bp.route('/<int:campaign_id>/progress')
@login_required
def progress(campaign_id):
    """Get campaign progress"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.user_id != current_user.id and not current_user.is_admin:
        return jsonify({'error': 'Access denied'})
    
    return jsonify({
        'status': campaign.status,
        'total': campaign.total_emails,
        'sent': campaign.sent_count,
        'opens': campaign.open_count,
        'clicks': campaign.click_count,
        'bounces': campaign.bounce_count,
        'unsubscribes': campaign.unsubscribe_count
    })
