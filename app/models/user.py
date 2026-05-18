"""
User model — core authentication table.
All roles (donor, seeker, hospital, blood_bank, admin) share this table.
"""
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager

ROLES = ['donor', 'seeker', 'hospital', 'blood_bank', 'admin']


class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)          # donor/seeker/hospital/blood_bank/admin
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # One-to-one profile relationships
    donor_profile = db.relationship('DonorProfile', backref='user', uselist=False, lazy=True,
                                    cascade='all, delete-orphan')
    seeker_profile = db.relationship('SeekerProfile', backref='user', uselist=False, lazy=True,
                                     cascade='all, delete-orphan')
    hospital_profile = db.relationship('HospitalProfile', backref='user', uselist=False, lazy=True,
                                       cascade='all, delete-orphan')
    blood_bank_profile = db.relationship('BloodBankProfile', backref='user', uselist=False, lazy=True,
                                         cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_dashboard_url(self):
        from flask import url_for
        mapping = {
            'donor': 'donor.dashboard',
            'seeker': 'seeker.dashboard',
            'hospital': 'hospital.dashboard',
            'blood_bank': 'blood_bank.dashboard',
            'admin': 'admin.dashboard',
        }
        return url_for(mapping.get(self.role, 'public.home'))

    def __repr__(self):
        return f'<User {self.email} [{self.role}]>'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
