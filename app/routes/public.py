"""Public routes — home, donor directory, public inventory, SOS, chatbot/help."""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from app.models.donor import DonorProfile, BLOOD_GROUPS, RH_FACTORS
from app.models.blood_bank import BloodBankProfile, Inventory
from app.models.hospital import HospitalProfile
from app.models.sos import SOSAlert
from app.models.user import User
from app.extensions import db
from app.services.i18n import set_language, SUPPORTED_LANGUAGES
from app.services.notification import notification_service
from datetime import datetime

public_bp = Blueprint('public', __name__, template_folder='templates')


@public_bp.route('/')
def home():
    from app.models.request import BloodRequest
    stats = {
        'donors':    DonorProfile.query.count(),
        'requests':  BloodRequest.query.count(),
        'banks':     BloodBankProfile.query.count(),
        'fulfilled': BloodRequest.query.filter_by(status='Completed').count(),
    }
    # Build inventory snapshot: total units per blood type across all banks
    all_types = ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+']
    snapshot = {}
    for bg in BLOOD_GROUPS:
        for rh in RH_FACTORS:
            bt = bg + rh
            total = db.session.query(
                db.func.sum(Inventory.units_available)
            ).filter(
                Inventory.blood_group == bg,
                Inventory.rh_factor == rh
            ).scalar() or 0
            snapshot[bt] = int(total)
    # Only show types in standard order
    inventory_snapshot = {bt: snapshot.get(bt, 0) for bt in all_types}
    return render_template('public/home.html', stats=stats,
                           inventory_snapshot=inventory_snapshot)


@public_bp.route('/directory')
def directory():
    bg   = request.args.get('blood_group', '')
    rh   = request.args.get('rh_factor', '')
    city = request.args.get('city', '')
    q    = DonorProfile.query.join(User).filter(User.is_active == True)
    if bg:   q = q.filter(DonorProfile.blood_group == bg)
    if rh:   q = q.filter(DonorProfile.rh_factor == rh)
    if city: q = q.filter(DonorProfile.address.ilike(f'%{city}%'))
    donors = q.order_by(DonorProfile.availability).all()
    return render_template('public/directory.html', donors=donors,
                           blood_groups=BLOOD_GROUPS, rh_factors=RH_FACTORS,
                           filters={'blood_group': bg, 'rh_factor': rh, 'city': city})


@public_bp.route('/inventory')
def inventory():
    city = request.args.get('city', '')
    bg   = request.args.get('blood_group', '')
    rh   = request.args.get('rh_factor', '')
    banks_q = BloodBankProfile.query.filter_by(is_public=True)
    if city: banks_q = banks_q.filter(BloodBankProfile.city.ilike(f'%{city}%'))
    banks = banks_q.all()
    inv_q = Inventory.query
    if bg: inv_q = inv_q.filter(Inventory.blood_group == bg)
    if rh: inv_q = inv_q.filter(Inventory.rh_factor == rh)
    inventory_items = inv_q.all()
    return render_template('public/inventory.html', banks=banks,
                           inventory=inventory_items, blood_groups=BLOOD_GROUPS,
                           rh_factors=RH_FACTORS,
                           filters={'city': city, 'blood_group': bg, 'rh_factor': rh})


@public_bp.route('/sos', methods=['GET', 'POST'])
def sos():
    if request.method == 'POST':
        from flask_login import current_user
        lat_raw = request.form.get('latitude', '').strip()
        lon_raw = request.form.get('longitude', '').strip()
        lat = float(lat_raw) if lat_raw else 17.6868
        lon = float(lon_raw) if lon_raw else 83.2185
        center_id   = request.form.get('center_id')
        center_type = request.form.get('center_type')
        center_name = request.form.get('center_name', '')
        bg = request.form.get('blood_group', '')
        rh = request.form.get('rh_factor', '')

        from flask_login import current_user as cu
        user_id = cu.id if cu.is_authenticated else None
        if not user_id:
            flash('Please log in to send an SOS alert.', 'warning')
            return redirect(url_for('auth.login'))

        alert = SOSAlert(
            user_id=user_id, latitude=lat, longitude=lon,
            blood_group=bg or None, rh_factor=rh or None,
            selected_center_id=int(center_id) if center_id else None,
            selected_center_type=center_type,
            selected_center_name=center_name,
            status='Active'
        )
        db.session.add(alert)
        db.session.commit()

        # Notify selected center
        if center_id and center_type:
            if center_type == 'hospital':
                hp = HospitalProfile.query.get(int(center_id))
                if hp:
                    notification_service.send_sos_alert(alert, hp.user.email, hp.hospital_name)
            elif center_type == 'blood_bank':
                bb = BloodBankProfile.query.get(int(center_id))
                if bb:
                    notification_service.send_sos_alert(alert, bb.user.email, bb.bank_name)

        flash('🚨 SOS Alert sent! The selected center has been notified.', 'danger')
        return redirect(url_for('public.sos'))

    hospitals = HospitalProfile.query.all()
    blood_banks = BloodBankProfile.query.filter_by(is_public=True).all()
    return render_template('public/sos.html', hospitals=hospitals,
                           blood_banks=blood_banks, blood_groups=BLOOD_GROUPS, rh_factors=RH_FACTORS)


@public_bp.route('/help')
def help_page():
    return render_template('public/chatbot.html')


@public_bp.route('/donate')
def about_donation():
    """Educational page about blood donation — inspired by eRaktKosh."""
    return render_template('public/about_donation.html')


@public_bp.route('/lang/<code>')
def set_lang(code):
    set_language(code)
    return redirect(request.referrer or url_for('public.home'))


@public_bp.route('/api/map-centers')
def map_centers():
    """Return all hospitals and blood banks as JSON for the home page Leaflet map."""
    hospitals = HospitalProfile.query.all()
    blood_banks = BloodBankProfile.query.filter_by(is_public=True).all()
    features = []
    for h in hospitals:
        if h.latitude and h.longitude:
            features.append({
                'type': 'hospital',
                'name': h.hospital_name,
                'lat': h.latitude, 'lng': h.longitude,
                'city': h.city or '',
                'phone': h.contact_phone or '',
            })
    for b in blood_banks:
        if b.latitude and b.longitude:
            features.append({
                'type': 'blood_bank',
                'name': b.bank_name,
                'lat': b.latitude, 'lng': b.longitude,
                'city': b.city or '',
                'phone': b.contact_phone or '',
            })
    from flask import jsonify
    return jsonify(features)
