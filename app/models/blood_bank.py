"""
Blood bank profile and inventory models.
Inventory is shared between blood banks and hospitals (owner_type field).
"""
from datetime import datetime
from app.extensions import db


class BloodBankProfile(db.Model):
    __tablename__ = 'blood_bank_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)

    bank_name = db.Column(db.String(150), nullable=False)
    reg_number = db.Column(db.String(80))
    city = db.Column(db.String(80))
    address = db.Column(db.Text)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    contact_phone = db.Column(db.String(20))
    whatsapp = db.Column(db.String(20))
    is_public = db.Column(db.Boolean, default=True)    # Visible in public search

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Inventory owned by this blood bank
    inventory = db.relationship('Inventory', backref='blood_bank',
                                primaryjoin="and_(Inventory.owner_id==BloodBankProfile.id, "
                                            "Inventory.owner_type=='blood_bank')",
                                foreign_keys='Inventory.owner_id', lazy=True,
                                overlaps='hospital')

    # Hospitals tied up with this blood bank
    hospital_links = db.relationship('HospitalBloodBankLink', backref='blood_bank', lazy=True,
                                     foreign_keys='HospitalBloodBankLink.blood_bank_id')

    def __repr__(self):
        return f'<BloodBankProfile {self.bank_name}>'


class Inventory(db.Model):
    """
    Unified inventory table for both hospitals and blood banks.
    owner_type: 'hospital' | 'blood_bank'
    owner_id: FK to the respective profile table.
    """
    __tablename__ = 'inventory'

    id = db.Column(db.Integer, primary_key=True)
    owner_type = db.Column(db.String(20), nullable=False)  # 'hospital' or 'blood_bank'
    owner_id = db.Column(db.Integer, nullable=False)

    blood_group = db.Column(db.String(5), nullable=False)   # A/B/AB/O
    rh_factor = db.Column(db.String(2), nullable=False)     # +/-
    units_available = db.Column(db.Integer, default=0)
    expiry_date = db.Column(db.Date)
    storage_location = db.Column(db.String(100))
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def blood_type(self):
        return f"{self.blood_group}{self.rh_factor}"

    @property
    def is_low_stock(self):
        """Flag for low-stock UI warning."""
        from flask import current_app
        threshold = current_app.config.get('LOW_STOCK_THRESHOLD', 5)
        return self.units_available <= threshold

    @property
    def is_expired(self):
        from datetime import date
        if not self.expiry_date:
            return False
        return self.expiry_date < date.today()

    def __repr__(self):
        return f'<Inventory {self.owner_type}:{self.owner_id} {self.blood_type} {self.units_available}u>'
