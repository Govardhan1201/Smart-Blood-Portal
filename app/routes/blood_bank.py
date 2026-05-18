"""Blood bank routes — dashboard, inventory management."""
from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.blood_bank import BloodBankProfile, Inventory
from app.models.donor import BLOOD_GROUPS, RH_FACTORS

blood_bank_bp = Blueprint('blood_bank', __name__, template_folder='../templates')


def role_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ('blood_bank', 'admin'):
            flash('Access denied.', 'danger')
            return redirect(url_for('public.home'))
        return f(*args, **kwargs)
    return decorated


@blood_bank_bp.route('/dashboard')
@login_required
@role_required
def dashboard():
    bb = current_user.blood_bank_profile
    inventory = Inventory.query.filter_by(owner_type='blood_bank', owner_id=bb.id).all()
    low_stock = [i for i in inventory if i.is_low_stock]
    expiring  = [i for i in inventory if i.expiry_date and (i.expiry_date - date.today()).days <= 7 and not i.is_expired]
    return render_template('blood_bank/dashboard.html', bb=bb,
                           inventory=inventory, low_stock=low_stock, expiring=expiring)


@blood_bank_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required
def profile():
    bb = current_user.blood_bank_profile
    if request.method == 'POST':
        bb.bank_name    = request.form.get('bank_name', bb.bank_name).strip()
        bb.city         = request.form.get('city', '').strip()
        bb.address      = request.form.get('address', '').strip()
        bb.contact_phone= request.form.get('contact_phone', '').strip()
        bb.whatsapp     = request.form.get('whatsapp', '').strip()
        bb.is_public    = bool(request.form.get('is_public'))
        lat = request.form.get('latitude', '').strip()
        lon = request.form.get('longitude', '').strip()
        bb.latitude  = float(lat) if lat else bb.latitude
        bb.longitude = float(lon) if lon else bb.longitude
        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('blood_bank.dashboard'))
    return render_template('blood_bank/profile.html', bb=bb)


@blood_bank_bp.route('/inventory', methods=['GET', 'POST'])
@login_required
@role_required
def inventory():
    bb = current_user.blood_bank_profile
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            inv = Inventory(
                owner_type='blood_bank', owner_id=bb.id,
                blood_group=request.form.get('blood_group', 'O'),
                rh_factor=request.form.get('rh_factor', '+'),
                units_available=int(request.form.get('units_available', 0)),
                storage_location=request.form.get('storage_location', '').strip()
            )
            exp = request.form.get('expiry_date', '').strip()
            if exp:
                try: inv.expiry_date = date.fromisoformat(exp)
                except: pass
            db.session.add(inv)
            flash('Stock added successfully.', 'success')
        elif action == 'update':
            inv_id = int(request.form.get('inv_id', 0))
            inv = Inventory.query.get(inv_id)
            if inv and inv.owner_id == bb.id and inv.owner_type == 'blood_bank':
                inv.units_available = int(request.form.get('units_available', inv.units_available))
                inv.last_updated = datetime.utcnow()
                flash('Stock updated.', 'success')
        elif action == 'delete':
            inv_id = int(request.form.get('inv_id', 0))
            inv = Inventory.query.get(inv_id)
            if inv and inv.owner_id == bb.id:
                db.session.delete(inv)
                flash('Item removed.', 'info')
        db.session.commit()
        return redirect(url_for('blood_bank.inventory'))
    items = Inventory.query.filter_by(owner_type='blood_bank', owner_id=bb.id).all()
    return render_template('blood_bank/inventory.html', items=items,
                           blood_groups=BLOOD_GROUPS, rh_factors=RH_FACTORS)
