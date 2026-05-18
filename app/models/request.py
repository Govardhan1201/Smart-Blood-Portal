"""
BloodRequest, Match, and Notification models.
Core of the request → matching → response workflow.
"""
from datetime import datetime
from app.extensions import db

REQUEST_STATUS = ['Pending', 'Matched', 'Accepted', 'Completed', 'Cancelled']
URGENCY_LEVELS = ['Normal', 'Urgent', 'Critical']
MATCH_RESPONSE = ['Pending', 'Accepted', 'Declined']


class BloodRequest(db.Model):
    __tablename__ = 'blood_requests'

    id = db.Column(db.Integer, primary_key=True)

    # Either a seeker or a hospital raises the request
    seeker_id = db.Column(db.Integer, db.ForeignKey('seeker_profiles.id'), nullable=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey('hospital_profiles.id'), nullable=True)
    request_by_role = db.Column(db.String(20), nullable=False)  # 'seeker' or 'hospital'

    blood_group = db.Column(db.String(5), nullable=False)
    rh_factor = db.Column(db.String(2), nullable=False)
    units_needed = db.Column(db.Integer, nullable=False, default=1)

    urgency = db.Column(db.String(20), default='Normal')         # Normal/Urgent/Critical
    hospital_name = db.Column(db.String(150))
    patient_notes = db.Column(db.Text)

    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)

    status = db.Column(db.String(20), default='Pending')         # Pending/Matched/Accepted/Completed/Cancelled

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    matches = db.relationship('Match', backref='request', lazy=True, cascade='all, delete-orphan')
    donations = db.relationship('Donation', backref='request', lazy=True,
                                foreign_keys='Donation.request_id')

    @property
    def blood_type(self):
        return f"{self.blood_group}{self.rh_factor}"

    @property
    def urgency_class(self):
        """Bootstrap badge class for urgency level."""
        return {'Normal': 'success', 'Urgent': 'warning', 'Critical': 'danger'}.get(self.urgency, 'secondary')

    @property
    def status_class(self):
        return {
            'Pending': 'warning', 'Matched': 'info',
            'Accepted': 'primary', 'Completed': 'success', 'Cancelled': 'secondary'
        }.get(self.status, 'secondary')

    def __repr__(self):
        return f'<BloodRequest #{self.id} {self.blood_type} [{self.status}]>'


class Match(db.Model):
    """Represents a donor matched to a specific blood request."""
    __tablename__ = 'matches'

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey('blood_requests.id'), nullable=False)
    donor_id = db.Column(db.Integer, db.ForeignKey('donor_profiles.id'), nullable=False)

    distance_km = db.Column(db.Float)
    response = db.Column(db.String(20), default='Pending')  # Pending/Accepted/Declined
    notified_at = db.Column(db.DateTime)
    responded_at = db.Column(db.DateTime)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship
    notifications = db.relationship('Notification', backref='match', lazy=True,
                                    cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Match req={self.request_id} donor={self.donor_id} [{self.response}]>'


class Notification(db.Model):
    """Tracks notification attempts for each match."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('matches.id'), nullable=False)
    channel = db.Column(db.String(20))      # email / sms / web
    status = db.Column(db.String(20))       # Sent / Failed / Responded
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Notification match={self.match_id} [{self.channel}] [{self.status}]>'
