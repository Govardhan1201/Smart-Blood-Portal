"""Admin routes — analytics dashboard, user management."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models.user import User
from app.models.donor import DonorProfile, Donation
from app.models.blood_bank import Inventory
from app.models.request import BloodRequest, Match
from app.models.sos import SOSAlert

admin_bp = Blueprint('admin', __name__, template_folder='../templates')


def role_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('public.home'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required
@role_required
def dashboard():
    stats = {
        'total_donors':    DonorProfile.query.count(),
        'total_seekers':   User.query.filter_by(role='seeker').count(),
        'total_hospitals': User.query.filter_by(role='hospital').count(),
        'total_banks':     User.query.filter_by(role='blood_bank').count(),
        'total_requests':  BloodRequest.query.count(),
        'active_requests': BloodRequest.query.filter(BloodRequest.status.in_(['Pending','Matched'])).count(),
        'fulfilled':       BloodRequest.query.filter_by(status='Completed').count(),
        'sos_active':      SOSAlert.query.filter_by(status='Active').count(),
    }
    # Blood group demand (requests per blood group) — converted to plain lists for JSON
    blood_demand_rows = db.session.query(
        BloodRequest.blood_group, BloodRequest.rh_factor,
        db.func.count(BloodRequest.id).label('cnt')
    ).group_by(BloodRequest.blood_group, BloodRequest.rh_factor).all()
    blood_demand = [[r.blood_group, r.rh_factor, r.cnt] for r in blood_demand_rows]

    # Inventory supply — converted to plain lists for JSON
    blood_supply_rows = db.session.query(
        Inventory.blood_group, Inventory.rh_factor,
        db.func.sum(Inventory.units_available).label('units')
    ).group_by(Inventory.blood_group, Inventory.rh_factor).all()
    blood_supply = [[r.blood_group, r.rh_factor, int(r.units or 0)] for r in blood_supply_rows]


    recent_requests = BloodRequest.query.order_by(BloodRequest.created_at.desc()).limit(10).all()
    recent_sos      = SOSAlert.query.order_by(SOSAlert.created_at.desc()).limit(5).all()

    # Low stock across all inventory
    all_inventory = Inventory.query.all()
    low_stock = [i for i in all_inventory if i.is_low_stock]

    users = User.query.order_by(User.created_at.desc()).limit(20).all()

    return render_template('admin/dashboard.html',
                           stats=stats, blood_demand=blood_demand,
                           blood_supply=blood_supply,
                           recent_requests=recent_requests,
                           recent_sos=recent_sos, low_stock=low_stock, users=users)


@admin_bp.route('/users')
@login_required
@role_required
def users():
    all_users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users)


@admin_bp.route('/users/<int:uid>/toggle', methods=['POST'])
@login_required
@role_required
def toggle_user(uid):
    user = User.query.get_or_404(uid)
    if user.role == 'admin':
        flash('Cannot deactivate admin accounts.', 'warning')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        flash(f'User {"activated" if user.is_active else "deactivated"}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/requests')
@login_required
@role_required
def requests():
    all_requests = BloodRequest.query.order_by(BloodRequest.created_at.desc()).all()
    return render_template('admin/requests.html', requests=all_requests)


@admin_bp.route('/confirm-donation/<int:match_id>', methods=['POST'])
@login_required
@role_required
def confirm_donation(match_id):
    from datetime import date
    from app.models.donor import Donation
    match = Match.query.get_or_404(match_id)
    donor = match.donor
    donation = Donation(
        donor_id=donor.id, request_id=match.request_id,
        donation_date=date.today(), units=1, confirmed_by=current_user.id
    )
    db.session.add(donation)
    donor.donation_count += 1
    donor.last_donation_date = date.today()
    match.request.status = 'Completed'
    db.session.commit()
    flash(f'Donation confirmed! Total donations for this donor: {donor.donation_count}', 'success')
    return redirect(url_for('admin.requests'))
