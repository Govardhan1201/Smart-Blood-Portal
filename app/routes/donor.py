"""Donor routes — dashboard, profile, history, certificate, availability toggle."""
import os
from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_file, Response
from flask_login import login_required, current_user
from app.extensions import db
from app.models.donor import DonorProfile, Donation, BLOOD_GROUPS, RH_FACTORS, AVAILABILITY_CHOICES
from app.models.request import BloodRequest, Match
from app.models.document import Document
from app.services.certificate import generate_certificate_html
from werkzeug.utils import secure_filename

donor_bp = Blueprint('donor', __name__, template_folder='../templates')

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}


def role_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'donor':
            flash('Access denied.', 'danger')
            return redirect(url_for('public.home'))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@donor_bp.route('/dashboard')
@login_required
@role_required
def dashboard():
    profile = current_user.donor_profile
    # Active requests matching this donor's blood type
    active_matches = (Match.query
                      .filter_by(donor_id=profile.id, response='Pending')
                      .join(BloodRequest)
                      .filter(BloodRequest.status.in_(['Pending', 'Matched']))
                      .order_by(BloodRequest.created_at.desc())
                      .limit(10).all())
    recent_donations = Donation.query.filter_by(donor_id=profile.id).order_by(Donation.donation_date.desc()).limit(5).all()
    milestone = (profile.donation_count // 3) * 3 if profile.donation_count >= 3 else 0
    return render_template('donor/dashboard.html', profile=profile,
                           active_matches=active_matches,
                           recent_donations=recent_donations,
                           milestone=milestone)


@donor_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required
def profile():
    p = current_user.donor_profile
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name', current_user.full_name).strip()
        current_user.phone = request.form.get('phone', '').strip()
        p.blood_group = request.form.get('blood_group', p.blood_group)
        p.rh_factor = request.form.get('rh_factor', p.rh_factor)
        p.gender = request.form.get('gender', '').strip() or None
        age_str = request.form.get('age', '').strip()
        p.age = int(age_str) if age_str.isdigit() else None
        p.address = request.form.get('address', '').strip()
        lat = request.form.get('latitude', '').strip()
        lon = request.form.get('longitude', '').strip()
        p.latitude  = float(lat) if lat else p.latitude
        p.longitude = float(lon) if lon else p.longitude
        last_don = request.form.get('last_donation_date', '').strip()
        if last_don:
            try:
                p.last_donation_date = date.fromisoformat(last_don)
            except ValueError:
                pass
        p.availability = request.form.get('availability', p.availability)

        # Handle file upload
        if 'health_report' in request.files:
            file = request.files['health_report']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(f"donor_{p.id}_{file.filename}")
                upload_dir = current_app.config['UPLOAD_FOLDER']
                os.makedirs(upload_dir, exist_ok=True)
                filepath = os.path.join(upload_dir, filename)
                file.save(filepath)
                doc = Document(donor_id=p.id, filename=filename,
                               original_name=file.filename, doc_type='health_report',
                               file_size=os.path.getsize(filepath))
                db.session.add(doc)
                flash('Health report uploaded. ⚠️ Note: uploads are for preliminary review only — final eligibility requires formal medical screening.', 'info')

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('donor.profile'))

    return render_template('donor/profile.html', profile=p,
                           blood_groups=BLOOD_GROUPS, rh_factors=RH_FACTORS,
                           availability_choices=AVAILABILITY_CHOICES)


@donor_bp.route('/toggle-availability', methods=['POST'])
@login_required
@role_required
def toggle_availability():
    p = current_user.donor_profile
    options = AVAILABILITY_CHOICES
    idx = options.index(p.availability) if p.availability in options else 0
    p.availability = options[(idx + 1) % len(options)]
    db.session.commit()
    flash(f'Availability set to: {p.availability}', 'success')
    return redirect(url_for('donor.dashboard'))


@donor_bp.route('/history')
@login_required
@role_required
def history():
    donations = (Donation.query
                 .filter_by(donor_id=current_user.donor_profile.id)
                 .order_by(Donation.donation_date.desc()).all())
    return render_template('donor/history.html', donations=donations)


@donor_bp.route('/respond/<int:match_id>/<action>', methods=['POST'])
@login_required
@role_required
def respond(match_id, action):
    match = Match.query.get_or_404(match_id)
    if match.donor_id != current_user.donor_profile.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('donor.dashboard'))
    if action == 'accept':
        match.response = 'Accepted'
        match.request.status = 'Accepted'
        flash('Thank you! Your response has been recorded. Please contact the hospital.', 'success')
    elif action == 'decline':
        match.response = 'Declined'
        flash('Response recorded.', 'info')
    from datetime import datetime
    match.responded_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for('donor.dashboard'))


@donor_bp.route('/certificate/<int:milestone>')
@login_required
@role_required
def certificate(milestone):
    p = current_user.donor_profile
    if p.donation_count < milestone or milestone % 3 != 0:
        flash('Certificate not yet available.', 'warning')
        return redirect(url_for('donor.history'))
    html = generate_certificate_html(current_user.full_name, p.donation_count, milestone)
    return Response(html, mimetype='text/html')
