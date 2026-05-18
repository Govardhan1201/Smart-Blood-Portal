"""
Seeker profile model.
"""
from datetime import datetime
from app.extensions import db


class SeekerProfile(db.Model):
    __tablename__ = 'seeker_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)

    address = db.Column(db.Text)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Blood requests raised by this seeker
    requests = db.relationship('BloodRequest', backref='seeker', lazy=True,
                               foreign_keys='BloodRequest.seeker_id')

    def __repr__(self):
        return f'<SeekerProfile user_id={self.user_id}>'
