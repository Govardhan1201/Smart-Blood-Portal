"""Authentication routes — signup, login, logout, role-based redirect."""
import json
import re
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models.user import User
from app.models.donor import DonorProfile, BLOOD_GROUPS, RH_FACTORS
from app.models.seeker import SeekerProfile
from app.models.hospital import HospitalProfile
from app.models.blood_bank import BloodBankProfile, Inventory

auth_bp = Blueprint('auth', __name__, template_folder='../templates')

ROLE_LABELS = {
    'donor': '🩸 Donor',
    'seeker': '🏥 Seeker / Patient',
    'hospital': '🏨 Hospital',
    'blood_bank': '🏦 Blood Bank',
}

# Blood type keys used by inventory form inputs (pos=+, neg=-)
_INV_KEYS = {
    'O+': 'inv_Opos', 'O-': 'inv_Oneg',
    'A+': 'inv_Apos', 'A-': 'inv_Aneg',
    'B+': 'inv_Bpos', 'B-': 'inv_Bneg',
    'AB+': 'inv_ABpos', 'AB-': 'inv_ABneg',
}


def _safe_float(val, default=None):
    try:
        return float(val) if val and val.strip() else default
    except (ValueError, AttributeError):
        return default


def _safe_int(val, default=None):
    try:
        return int(val) if val and str(val).strip() else default
    except (ValueError, AttributeError):
        return default


@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(current_user.get_dashboard_url())

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email     = request.form.get('email', '').strip().lower()
        phone     = request.form.get('phone', '').strip()
        role      = request.form.get('role', '').strip()
        password  = request.form.get('password', '')
        confirm   = request.form.get('confirm_password', '')

        # Common validation
        errors = []
        if not full_name:            errors.append('Full name / facility name is required.')
        if not email:                errors.append('Email is required.')
        if role not in ROLE_LABELS:  errors.append('Please select a valid role.')
        if len(password) < 8:        errors.append('Password must be at least 8 characters.')
        if password != confirm:      errors.append('Passwords do not match.')
        if User.query.filter_by(email=email).first():
            errors.append('An account with this email already exists.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('auth/signup.html', roles=ROLE_LABELS, form_data=request.form)

        # Create base user
        user = User(full_name=full_name, email=email, phone=phone, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()   # get user.id before commit

        # ── Facility shared fields ──────────────────────────────────────────
        city       = request.form.get('city', '').strip()
        address    = request.form.get('address', '').strip()
        reg_number = request.form.get('reg_number', '').strip()
        latitude   = _safe_float(request.form.get('latitude', ''))
        longitude  = _safe_float(request.form.get('longitude', ''))

        if role == 'donor':
            db.session.add(DonorProfile(user_id=user.id, blood_group='O', rh_factor='+'))

        elif role == 'seeker':
            db.session.add(SeekerProfile(user_id=user.id))

        elif role == 'hospital':
            facilities_list = request.form.getlist('facilities')
            total_beds      = _safe_int(request.form.get('total_beds', ''))

            profile = HospitalProfile(
                user_id=user.id,
                hospital_name=full_name,
                reg_number=reg_number or None,
                city=city or None,
                address=address or None,
                latitude=latitude,
                longitude=longitude,
                contact_phone=phone or None,
                facilities=json.dumps(facilities_list) if facilities_list else None,
                total_beds=total_beds,
            )
            db.session.add(profile)

        elif role == 'blood_bank':
            whatsapp = request.form.get('whatsapp', '').strip()
            profile = BloodBankProfile(
                user_id=user.id,
                bank_name=full_name,
                reg_number=reg_number or None,
                city=city or None,
                address=address or None,
                latitude=latitude,
                longitude=longitude,
                contact_phone=phone or None,
                whatsapp=whatsapp or None,
                is_public=True,
            )
            db.session.add(profile)
            db.session.flush()   # need profile.id for inventory

            # Save initial inventory entries
            for blood_type, form_key in _INV_KEYS.items():
                # Normalise key: inv_Opos → form field name
                # Template uses: name="inv_{{ bt | replace('+','pos') | replace('-','neg') }}"
                bg, rh = (blood_type[:-1], blood_type[-1]) if len(blood_type) == 2 else (blood_type[:2], blood_type[2])
                units_raw = request.form.get(form_key, '0')
                units = _safe_int(units_raw, 0)
                if units and units > 0:
                    inv = Inventory(
                        owner_type='blood_bank',
                        owner_id=profile.id,
                        blood_group=bg,
                        rh_factor=rh,
                        units_available=units,
                    )
                    db.session.add(inv)

        db.session.commit()
        login_user(user)
        flash(f'Welcome, {full_name}! Your account is ready.', 'success')
        return redirect(user.get_dashboard_url())

    return render_template('auth/signup.html', roles=ROLE_LABELS, form_data={})


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(current_user.get_dashboard_url())

    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password) and user.is_active:
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.full_name}!', 'success')
            return redirect(next_page or user.get_dashboard_url())

        flash('Invalid email or password. Please try again.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('public.home'))
