"""
Hospital profile and hospital-blood bank tie-up models.
Hospitals can raise requests, review donor documents, and maintain inventory.
"""
from datetime import datetime
from app.extensions import db


class HospitalProfile(db.Model):
    __tablename__ = 'hospital_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)

    hospital_name = db.Column(db.String(150), nullable=False)
    reg_number = db.Column(db.String(80))
    address = db.Column(db.Text)
    city = db.Column(db.String(80))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    contact_phone = db.Column(db.String(20))
    whatsapp = db.Column(db.String(20))
    emergency_contact = db.Column(db.String(20))
    facilities = db.Column(db.Text)          # JSON list: ["ICU", "Emergency Ward", ...]
    total_beds = db.Column(db.Integer)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Inventory owned by this hospital
    inventory = db.relationship('Inventory', backref='hospital',
                                primaryjoin="and_(Inventory.owner_id==HospitalProfile.id, "
                                            "Inventory.owner_type=='hospital')",
                                foreign_keys='Inventory.owner_id', lazy=True,
                                overlaps='blood_bank,inventory')

    # Tie-ups with blood banks
    blood_bank_links = db.relationship('HospitalBloodBankLink', backref='hospital', lazy=True,
                                       foreign_keys='HospitalBloodBankLink.hospital_id')

    # Blood requests raised by this hospital
    requests = db.relationship('BloodRequest', backref='hospital', lazy=True,
                               foreign_keys='BloodRequest.hospital_id')

    def __repr__(self):
        return f'<HospitalProfile {self.hospital_name}>'


class HospitalBloodBankLink(db.Model):
    """Tracks tie-up relationships between hospitals and blood banks."""
    __tablename__ = 'hospital_blood_bank_links'

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey('hospital_profiles.id'), nullable=False)
    blood_bank_id = db.Column(db.Integer, db.ForeignKey('blood_bank_profiles.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<HospitalBBLink hosp={self.hospital_id} bb={self.blood_bank_id}>'
