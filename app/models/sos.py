"""
SOS Alert model — emergency requests with location capture.
"""
from datetime import datetime
from app.extensions import db


class SOSAlert(db.Model):
    __tablename__ = 'sos_alerts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    blood_group = db.Column(db.String(5))   # Optional — provided for faster matching
    rh_factor = db.Column(db.String(2))

    # Center selected by the user from the map
    selected_center_id = db.Column(db.Integer)
    selected_center_type = db.Column(db.String(20))  # 'hospital' or 'blood_bank'
    selected_center_name = db.Column(db.String(150))

    status = db.Column(db.String(20), default='Active')  # Active / Resolved
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)

    # Relationship back to the user
    user = db.relationship('User', backref='sos_alerts', lazy=True)

    def __repr__(self):
        return f'<SOSAlert #{self.id} user={self.user_id} [{self.status}]>'
