"""Seeker routes — dashboard, create request, request detail."""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.request import BloodRequest, Match, Notification
from app.models.donor import DonorProfile, BLOOD_GROUPS, RH_FACTORS
from app.models.seeker import SeekerProfile
from app.services.matching import find_matched_donors
from app.services.notification import notification_service

seeker_bp = Blueprint('seeker', __name__, template_folder='../templates')

URGENCY_LEVELS = ['Normal', 'Urgent', 'Critical']


def role_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ('seeker', 'admin'):
            flash('Access denied.', 'danger')
            return redirect(url_for('public.home'))
        return f(*args, **kwargs)
    return decorated


@seeker_bp.route('/dashboard')
@login_required
@role_required
def dashboard():
    sp = current_user.seeker_profile
    my_requests = (BloodRequest.query
                   .filter_by(seeker_id=sp.id if sp else None)
                   .order_by(BloodRequest.created_at.desc()).all())
    return render_template('seeker/dashboard.html', requests=my_requests)


@seeker_bp.route('/request/new', methods=['GET', 'POST'])
@login_required
@role_required
def new_request():
    sp = current_user.seeker_profile
    if request.method == 'POST':
        blood_group  = request.form.get('blood_group', '')
        rh_factor    = request.form.get('rh_factor', '+')
        units        = int(request.form.get('units_needed', 1))
        urgency      = request.form.get('urgency', 'Normal')
        hosp_name    = request.form.get('hospital_name', '').strip()
        notes        = request.form.get('patient_notes', '').strip()
        lat          = request.form.get('latitude', '').strip()
        lon          = request.form.get('longitude', '').strip()

        if blood_group not in BLOOD_GROUPS:
            flash('Please select a valid blood group.', 'danger')
            return redirect(url_for('seeker.new_request'))

        req = BloodRequest(
            seeker_id=sp.id, request_by_role='seeker',
            blood_group=blood_group, rh_factor=rh_factor,
            units_needed=units, urgency=urgency,
            hospital_name=hosp_name, patient_notes=notes,
            latitude=float(lat) if lat else None,
            longitude=float(lon) if lon else None,
            status='Pending'
        )
        db.session.add(req)
        db.session.flush()

        # Run matching engine
        from flask import current_app
        all_donors = DonorProfile.query.all()
        req_lat = req.latitude or 17.6868
        req_lon = req.longitude or 83.2185

        matched = find_matched_donors(
            request_blood_group=blood_group,
            request_rh_factor=rh_factor,
            request_lat=req_lat,
            request_lon=req_lon,
            all_donors=all_donors,
            radius_km=current_app.config['MATCH_RADIUS_KM'],
            eligibility_days=current_app.config['DONOR_ELIGIBILITY_DAYS'],
            max_results=current_app.config['MAX_MATCHED_DONORS'],
        )

        notified = 0
        for donor_profile, dist_km in matched:
            match = Match(request_id=req.id, donor_id=donor_profile.id,
                          distance_km=dist_km, response='Pending',
                          notified_at=datetime.utcnow())
            db.session.add(match)
            db.session.flush()
            # Send email notification
            sent = notification_service.send_donor_alert(match, req, donor_profile.user)
            notif = Notification(match_id=match.id, channel='email',
                                 status='Sent' if sent else 'Failed')
            db.session.add(notif)
            if sent:
                notified += 1

        if matched:
            req.status = 'Matched'

        db.session.commit()
        flash(f'Request created! {len(matched)} compatible donor(s) found, {notified} notified.', 'success')
        return redirect(url_for('seeker.request_detail', req_id=req.id))

    return render_template('seeker/create_request.html',
                           blood_groups=BLOOD_GROUPS, rh_factors=RH_FACTORS,
                           urgency_levels=URGENCY_LEVELS,
                           seeker_profile=sp)


@seeker_bp.route('/request/<int:req_id>')
@login_required
@role_required
def request_detail(req_id):
    req = BloodRequest.query.get_or_404(req_id)
    sp  = current_user.seeker_profile
    if req.seeker_id != sp.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('seeker.dashboard'))
    matches = (Match.query.filter_by(request_id=req.id)
               .order_by(Match.distance_km).all())
    return render_template('seeker/request_detail.html', req=req, matches=matches)


@seeker_bp.route('/request/<int:req_id>/cancel', methods=['POST'])
@login_required
@role_required
def cancel_request(req_id):
    req = BloodRequest.query.get_or_404(req_id)
    if req.seeker_id != current_user.seeker_profile.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('seeker.dashboard'))
    req.status = 'Cancelled'
    db.session.commit()
    flash('Request cancelled.', 'info')
    return redirect(url_for('seeker.dashboard'))
