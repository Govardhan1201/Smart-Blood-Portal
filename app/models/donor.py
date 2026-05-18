"""
Donor-related models: DonorProfile and Donation history.
"""
from datetime import datetime, date
from app.extensions import db

BLOOD_GROUPS = ['A', 'B', 'AB', 'O']
RH_FACTORS = ['+', '-']
AVAILABILITY_CHOICES = ['Available', 'Busy', 'Not Available']
VERIFICATION_CHOICES = ['Pending', 'Reviewed', 'Approved', 'Rejected']


class DonorProfile(db.Model):
    __tablename__ = 'donor_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)

    blood_group = db.Column(db.String(5), nullable=False)        # A/B/AB/O
    rh_factor = db.Column(db.String(2), nullable=False)          # +/-
    gender = db.Column(db.String(10))                            # Optional
    age = db.Column(db.Integer)                                  # Optional
    address = db.Column(db.Text)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)

    last_donation_date = db.Column(db.Date)
    availability = db.Column(db.String(20), default='Available')
    donation_count = db.Column(db.Integer, default=0)

    # Verification by hospital staff
    verification_status = db.Column(db.String(20), default='Pending')
    review_notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    donations = db.relationship('Donation', backref='donor', lazy=True, cascade='all, delete-orphan')
    documents = db.relationship('Document', backref='donor', lazy=True, cascade='all, delete-orphan')
    matches = db.relationship('Match', backref='donor', lazy=True)

    @property
    def blood_type(self):
        """Returns combined blood type string e.g. 'A+'"""
        return f"{self.blood_group}{self.rh_factor}"

    @property
    def is_eligible(self):
        """
        A donor is eligible if they have never donated,
        or if their last donation was more than 90 days ago.
        """
        if not self.last_donation_date:
            return True
        delta = (date.today() - self.last_donation_date).days
        return delta >= 90

    @property
    def days_since_last_donation(self):
        if not self.last_donation_date:
            return None
        return (date.today() - self.last_donation_date).days

    def __repr__(self):
        return f'<DonorProfile user_id={self.user_id} {self.blood_type}>'


class Donation(db.Model):
    """Records confirmed donation events."""
    __tablename__ = 'donations'

    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('donor_profiles.id'), nullable=False)
    request_id = db.Column(db.Integer, db.ForeignKey('blood_requests.id'), nullable=True)
    donation_date = db.Column(db.Date, nullable=False, default=date.today)
    units = db.Column(db.Integer, default=1)
    confirmed_by = db.Column(db.Integer, db.ForeignKey('users.id'))   # Hospital / Admin user
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Donation donor={self.donor_id} date={self.donation_date}>'
