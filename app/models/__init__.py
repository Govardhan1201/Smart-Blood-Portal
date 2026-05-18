"""
Models package — import all models here so SQLAlchemy registers them
before db.create_all() is called in the app factory.
"""
from app.models.user import User
from app.models.donor import DonorProfile, Donation
from app.models.seeker import SeekerProfile
from app.models.hospital import HospitalProfile, HospitalBloodBankLink
from app.models.blood_bank import BloodBankProfile, Inventory
from app.models.request import BloodRequest, Match, Notification
from app.models.sos import SOSAlert
from app.models.document import Document

__all__ = [
    'User', 'DonorProfile', 'Donation', 'SeekerProfile',
    'HospitalProfile', 'HospitalBloodBankLink',
    'BloodBankProfile', 'Inventory',
    'BloodRequest', 'Match', 'Notification',
    'SOSAlert', 'Document',
]
