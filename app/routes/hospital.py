"""Hospital routes — dashboard, requests, inventory, donor document review."""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.request import BloodRequest, Match, Notification
from app.models.donor import DonorProfile, BLOOD_GROUPS, RH_FACTORS
from app.models.hospital import HospitalProfile
from app.models.blood_bank import Inventory
from app.models.document import Document
from app.services.matching import find_matched_donors
from app.services.notification import notification_service

hospital_bp = Blueprint('hospital', __name__, template_folder='../templates')
URGENCY_LEVELS = ['Normal', 'Urgent', 'Critical']


def role_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ('hospital', 'admin'):
            flash('Access denied.', 'danger')
            return redirect(url_for('public.home'))
        return f(*args, **kwargs)
    return decorated


@hospital_bp.route('/dashboard')
@login_required
@role_required
def dashboard():
    hp = current_user.hospital_profile
    my_requests = (BloodRequest.query.filter_by(hospital_id=hp.id)
                   .order_by(BloodRequest.created_at.desc()).limit(20).all())
    inventory = Inventory.query.filter_by(owner_type='hospital', owner_id=hp.id).all()
    pending_docs = Document.query.join(DonorProfile).filter(
        DonorProfile.verification_status == 'Pending').limit(10).all()
    return render_template('hospital/dashboard.html', hp=hp,
                           requests=my_requests, inventory=inventory,
                           pending_docs=pending_docs)


@hospital_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required
def profile():
    hp = current_user.hospital_profile
    if request.method == 'POST':
        hp.hospital_name = request.form.get('hospital_name', hp.hospital_name).strip()
        hp.city = request.form.get('city', '').strip()
        hp.address = request.form.get('address', '').strip()
        hp.contact_phone = request.form.get('contact_phone', '').strip()
        hp.whatsapp = request.form.get('whatsapp', '').strip()
        hp.emergency_contact = request.form.get('emergency_contact', '').strip()
        lat = request.form.get('latitude', '').strip()
        lon = request.form.get('longitude', '').strip()
        hp.latitude  = float(lat) if lat else hp.latitude
        hp.longitude = float(lon) if lon else hp.longitude
        current_user.phone = request.form.get('phone', '').strip()
        db.session.commit()
        flash('Hospital profile updated!', 'success')
        return redirect(url_for('hospital.dashboard'))
    return render_template('hospital/profile.html', hp=hp)


@hospital_bp.route('/request/new', methods=['GET', 'POST'])
@login_required
@role_required
def new_request():
    hp = current_user.hospital_profile
    if request.method == 'POST':
        blood_group = request.form.get('blood_group', '')
        rh_factor   = request.form.get('rh_factor', '+')
        units       = int(request.form.get('units_needed', 1))
        urgency     = request.form.get('urgency', 'Normal')
        notes       = request.form.get('patient_notes', '').strip()
        req = BloodRequest(
            hospital_id=hp.id, request_by_role='hospital',
            blood_group=blood_group, rh_factor=rh_factor,
            units_needed=units, urgency=urgency,
            hospital_name=hp.hospital_name, patient_notes=notes,
            latitude=hp.latitude, longitude=hp.longitude, status='Pending'
        )
        db.session.add(req)
        db.session.flush()
        from flask import current_app
        all_donors = DonorProfile.query.all()
        matched = find_matched_donors(blood_group, rh_factor,
                                      hp.latitude or 17.6868, hp.longitude or 83.2185,
                                      all_donors, current_app.config['MATCH_RADIUS_KM'],
                                      current_app.config['DONOR_ELIGIBILITY_DAYS'],
                                      current_app.config['MAX_MATCHED_DONORS'])
        for donor_profile, dist_km in matched:
            m = Match(request_id=req.id, donor_id=donor_profile.id,
                      distance_km=dist_km, response='Pending',
                      notified_at=datetime.utcnow())
            db.session.add(m)
            db.session.flush()
            notification_service.send_donor_alert(m, req, donor_profile.user)
            db.session.add(Notification(match_id=m.id, channel='email', status='Sent'))
        if matched:
            req.status = 'Matched'
        db.session.commit()
        flash(f'Request created! {len(matched)} donors matched.', 'success')
        return redirect(url_for('hospital.request_detail', req_id=req.id))
    return render_template('hospital/new_request.html',
                           blood_groups=BLOOD_GROUPS, rh_factors=RH_FACTORS,
                           urgency_levels=URGENCY_LEVELS)


@hospital_bp.route('/request/<int:req_id>')
@login_required
@role_required
def request_detail(req_id):
    req = BloodRequest.query.get_or_404(req_id)
    matches = Match.query.filter_by(request_id=req.id).order_by(Match.distance_km).all()
    return render_template('hospital/request_detail.html', req=req, matches=matches)


@hospital_bp.route('/inventory', methods=['GET', 'POST'])
@login_required
@role_required
def inventory():
    hp = current_user.hospital_profile
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            inv = Inventory(
                owner_type='hospital', owner_id=hp.id,
                blood_group=request.form.get('blood_group'),
                rh_factor=request.form.get('rh_factor'),
                units_available=int(request.form.get('units_available', 0)),
                storage_location=request.form.get('storage_location', '').strip()
            )
            exp = request.form.get('expiry_date', '').strip()
            if exp:
                from datetime import date
                try: inv.expiry_date = date.fromisoformat(exp)
                except: pass
            db.session.add(inv)
            flash('Inventory item added.', 'success')
        elif action == 'update':
            inv_id = int(request.form.get('inv_id', 0))
            inv = Inventory.query.get(inv_id)
            if inv and inv.owner_type == 'hospital' and inv.owner_id == hp.id:
                inv.units_available = int(request.form.get('units_available', inv.units_available))
                inv.last_updated = datetime.utcnow()
                flash('Inventory updated.', 'success')
        elif action == 'delete':
            inv_id = int(request.form.get('inv_id', 0))
            inv = Inventory.query.get(inv_id)
            if inv and inv.owner_type == 'hospital' and inv.owner_id == hp.id:
                db.session.delete(inv)
                flash('Inventory item removed.', 'info')
        db.session.commit()
        return redirect(url_for('hospital.inventory'))
    items = Inventory.query.filter_by(owner_type='hospital', owner_id=hp.id).all()
    return render_template('hospital/inventory.html', items=items,
                           blood_groups=BLOOD_GROUPS, rh_factors=RH_FACTORS)


@hospital_bp.route('/review/<int:donor_id>', methods=['GET', 'POST'])
@login_required
@role_required
def review_donor(donor_id):
    donor_profile = DonorProfile.query.get_or_404(donor_id)
    if request.method == 'POST':
        donor_profile.verification_status = request.form.get('status', donor_profile.verification_status)
        donor_profile.review_notes = request.form.get('notes', '').strip()
        db.session.commit()
        flash(f'Donor review status updated to: {donor_profile.verification_status}', 'success')
        return redirect(url_for('hospital.dashboard'))
    docs = Document.query.filter_by(donor_id=donor_id).all()
    return render_template('hospital/review_donor.html', donor=donor_profile, docs=docs)
