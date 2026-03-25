"""
Template Routes - Create and Manage Email Templates
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from datetime import datetime

from models import db, Template

templates_bp = Blueprint('templates', __name__)


@templates_bp.route('/')
@login_required
def index():
    """List all templates"""
    templates = Template.query.filter_by(user_id=current_user.id).order_by(Template.created_at.desc()).all()
    return render_template('templates.html', templates=templates)


@templates_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    """Create new template"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        subjects = request.form.get('subjects', '').strip()
        bodies = request.form.get('bodies', '').strip()
        
        # Validation
        errors = []
        if not name:
            errors.append('Template name is required')
        
        subject_list = [s.strip() for s in subjects.split('\n') if s.strip()]
        body_list = [b.strip() for b in bodies.split('===BODY===') if b.strip()]
        
        if len(subject_list) < 1:
            errors.append('At least one subject is required')
        if len(body_list) < 1:
            errors.append('At least one body is required')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('template_form.html', template=None)
        
        # Create template
        template = Template(
            user_id=current_user.id,
            name=name,
            subjects=subjects,
            bodies=bodies
        )
        db.session.add(template)
        db.session.commit()
        
        flash('Template created successfully!', 'success')
        return redirect(url_for('templates.index'))
    
    return render_template('template_form.html', template=None)


@templates_bp.route('/<int:template_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(template_id):
    """Edit template"""
    template = Template.query.get_or_404(template_id)
    
    if template.user_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('templates.index'))
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        subjects = request.form.get('subjects', '').strip()
        bodies = request.form.get('bodies', '').strip()
        
        # Validation
        errors = []
        if not name:
            errors.append('Template name is required')
        
        subject_list = [s.strip() for s in subjects.split('\n') if s.strip()]
        body_list = [b.strip() for b in bodies.split('===BODY===') if b.strip()]
        
        if len(subject_list) < 1:
            errors.append('At least one subject is required')
        if len(body_list) < 1:
            errors.append('At least one body is required')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('template_form.html', template=template)
        
        # Update template
        template.name = name
        template.subjects = subjects
        template.bodies = bodies
        template.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Template updated successfully!', 'success')
        return redirect(url_for('templates.index'))
    
    return render_template('template_form.html', template=template)


@templates_bp.route('/<int:template_id>/delete', methods=['POST'])
@login_required
def delete(template_id):
    """Delete template"""
    template = Template.query.get_or_404(template_id)
    
    if template.user_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('templates.index'))
    
    db.session.delete(template)
    db.session.commit()
    
    flash('Template deleted', 'success')
    return redirect(url_for('templates.index'))


@templates_bp.route('/<int:template_id>/preview')
@login_required
def preview(template_id):
    """Preview template"""
    template = Template.query.get_or_404(template_id)
    
    if template.user_id != current_user.id:
        return {'error': 'Access denied'}, 403
    
    return {
        'name': template.name,
        'subjects': template.get_subjects_list(),
        'bodies': template.get_bodies_list()
    }
