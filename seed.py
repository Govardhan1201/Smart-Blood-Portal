"""
Seed script -- creates demo data for all roles in Visakhapatnam.
Run with: python seed.py
Credentials: see README.md
"""
import os, sys
# Fix Windows console encoding
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import date, timedelta, datetime
from dotenv import load_dotenv
load_dotenv()

from run import app
from app.extensions import db
from app.models.user import User
from app.models.donor import DonorProfile, Donation
from app.models.seeker import SeekerProfile
from app.models.hospital import HospitalProfile
from app.models.blood_bank import BloodBankProfile, Inventory
from app.models.request import BloodRequest, Match
from app.models.sos import SOSAlert

PASSWORDS = {
    'admin':      'Admin@1234',
    'donor':      'Donor@1234',
    'seeker':     'Seeker@1234',
    'hospital':   'Hospital@1234',
    'blood_bank': 'BloodBank@1234',
}

with app.app_context():
    db.drop_all()
    db.create_all()
    print("[OK] Tables created.")

    # ── Admin ────────────────────────────────────────────────────
    admin = User(email='admin@bloodportal.com', role='admin', full_name='Admin User', phone='9000000000')
    admin.set_password(PASSWORDS['admin'])
    db.session.add(admin)

    # ── Donors ──────────────────────────────────────────────────
    donors_data = [
        ('Ravi Kumar',    'donor1@test.com', 'O', '+', 28, 'M', 17.7200, 83.3012, date.today()-timedelta(days=150)),
        ('Priya Lakshmi', 'donor2@test.com', 'A', '+', 24, 'F', 17.6800, 83.2100, date.today()-timedelta(days=95)),
        ('Suresh Babu',   'donor3@test.com', 'B', '-', 35, 'M', 17.7100, 83.2500, None),
        ('Anita Devi',    'donor4@test.com', 'AB','+', 30, 'F', 17.6950, 83.2300, date.today()-timedelta(days=200)),
        ('Kiran Reddy',   'donor5@test.com', 'O', '-', 22, 'M', 17.6750, 83.2050, date.today()-timedelta(days=100)),
    ]
    donor_profiles = []
    for name, email, bg, rh, age, gender, lat, lon, last_don in donors_data:
        u = User(email=email, role='donor', full_name=name, phone=f'90{len(donor_profiles)+1}0000000')
        u.set_password(PASSWORDS['donor'])
        db.session.add(u)
        db.session.flush()
        dp = DonorProfile(user_id=u.id, blood_group=bg, rh_factor=rh, age=age, gender=gender,
                          latitude=lat, longitude=lon, last_donation_date=last_don,
                          availability='Available', verification_status='Approved',
                          address='Visakhapatnam, Andhra Pradesh', donation_count=0)
        db.session.add(dp)
        donor_profiles.append(dp)
    db.session.flush()

    # ── Seekers ─────────────────────────────────────────────────
    seekers_data = [
        ('Meena Reddy',   'seeker1@test.com', 17.6900, 83.2200),
        ('Arun Sharma',   'seeker2@test.com', 17.7100, 83.2400),
        ('Lakshmi Bai',   'seeker3@test.com', 17.6700, 83.1900),
    ]
    seeker_profiles = []
    for name, email, lat, lon in seekers_data:
        u = User(email=email, role='seeker', full_name=name, phone=f'91{len(seeker_profiles)+1}0000000')
        u.set_password(PASSWORDS['seeker'])
        db.session.add(u)
        db.session.flush()
        sp = SeekerProfile(user_id=u.id, latitude=lat, longitude=lon, address='Visakhapatnam')
        db.session.add(sp)
        seeker_profiles.append(sp)
    db.session.flush()

    # ── Hospitals ────────────────────────────────────────────────
    hospitals_data = [
        ('hospital1@test.com', 'King George Hospital',     17.7082, 83.2988, '0891-2754000', '9000100001'),
        ('hospital2@test.com', 'NIMS Visakhapatnam',       17.6900, 83.2200, '0891-2555000', '9000100002'),
    ]
    hosp_profiles = []
    for email, name, lat, lon, phone, wa in hospitals_data:
        u = User(email=email, role='hospital', full_name=name, phone=phone)
        u.set_password(PASSWORDS['hospital'])
        db.session.add(u)
        db.session.flush()
        hp = HospitalProfile(user_id=u.id, hospital_name=name, city='Visakhapatnam',
                             address='Visakhapatnam, AP', latitude=lat, longitude=lon,
                             contact_phone=phone, whatsapp=wa, emergency_contact='108')
        db.session.add(hp)
        hosp_profiles.append(hp)
    db.session.flush()

    # Hospital inventory
    for hp in hosp_profiles:
        for bg, rh, units in [('O','+',10),('A','+',8),('B','+',3),('AB','+',5)]:
            db.session.add(Inventory(owner_type='hospital', owner_id=hp.id,
                                     blood_group=bg, rh_factor=rh, units_available=units,
                                     storage_location='Blood Bank Ward'))

    # ── Blood Banks ──────────────────────────────────────────────
    banks_data = [
        ('bloodbank1@test.com', 'Red Cross Blood Bank Vizag', 17.7200, 83.3100, '0891-2555111', '9000200001'),
        ('bloodbank2@test.com', 'Apollo Blood Bank',          17.6800, 83.2000, '0891-2666222', '9000200002'),
    ]
    bb_profiles = []
    for email, name, lat, lon, phone, wa in banks_data:
        u = User(email=email, role='blood_bank', full_name=name, phone=phone)
        u.set_password(PASSWORDS['blood_bank'])
        db.session.add(u)
        db.session.flush()
        bb = BloodBankProfile(user_id=u.id, bank_name=name, city='Visakhapatnam',
                              address='Visakhapatnam, AP', latitude=lat, longitude=lon,
                              contact_phone=phone, whatsapp=wa, is_public=True)
        db.session.add(bb)
        bb_profiles.append(bb)
    db.session.flush()

    # Blood bank inventory — all 8 types
    inventory_data = [
        ('O','-',15),('O','+',22),('A','-',8),('A','+',18),
        ('B','-',4),('B','+',12),('AB','-',3),('AB','+',9)
    ]
    for bb in bb_profiles:
        for bg, rh, units in inventory_data:
            units_v = units if bb == bb_profiles[0] else max(1, units-5)
            db.session.add(Inventory(
                owner_type='blood_bank', owner_id=bb.id,
                blood_group=bg, rh_factor=rh, units_available=units_v,
                expiry_date=date.today()+timedelta(days=60),
                storage_location='Cold Room A'
            ))

    # ── Blood Requests ───────────────────────────────────────────
    requests_data = [
        (seeker_profiles[0].id, 'O', '+', 2, 'Critical', 'King George Hospital', 17.6900, 83.2200),
        (seeker_profiles[1].id, 'A', '+', 1, 'Urgent',   'NIMS Visakhapatnam',   17.7100, 83.2400),
        (seeker_profiles[2].id, 'B', '-', 1, 'Normal',   'Apollo Hospital',       17.6700, 83.1900),
    ]
    req_objects = []
    for sk_id, bg, rh, units, urgency, hosp, lat, lon in requests_data:
        r = BloodRequest(seeker_id=sk_id, request_by_role='seeker',
                         blood_group=bg, rh_factor=rh, units_needed=units,
                         urgency=urgency, hospital_name=hosp,
                         latitude=lat, longitude=lon, status='Matched')
        db.session.add(r)
        req_objects.append(r)
    db.session.flush()

    # ── Matches ──────────────────────────────────────────────────
    m1 = Match(request_id=req_objects[0].id, donor_id=donor_profiles[0].id,
               distance_km=2.3, response='Accepted', notified_at=datetime.utcnow(), responded_at=datetime.utcnow())
    m2 = Match(request_id=req_objects[0].id, donor_id=donor_profiles[4].id,
               distance_km=3.1, response='Pending', notified_at=datetime.utcnow())
    m3 = Match(request_id=req_objects[1].id, donor_id=donor_profiles[1].id,
               distance_km=1.8, response='Pending', notified_at=datetime.utcnow())
    db.session.add_all([m1, m2, m3])

    # ── Donations ────────────────────────────────────────────────
    d1 = Donation(donor_id=donor_profiles[0].id, request_id=req_objects[0].id,
                  donation_date=date.today()-timedelta(days=150), units=1, confirmed_by=admin.id)
    d2 = Donation(donor_id=donor_profiles[0].id, donation_date=date.today()-timedelta(days=250), units=1)
    d3 = Donation(donor_id=donor_profiles[0].id, donation_date=date.today()-timedelta(days=350), units=1)
    donor_profiles[0].donation_count = 3
    db.session.add_all([d1, d2, d3])

    # ── SOS Alert ────────────────────────────────────────────────
    sos_user = seeker_profiles[0].user
    sos = SOSAlert(user_id=sos_user.id, latitude=17.6900, longitude=83.2200,
                   blood_group='O', rh_factor='+',
                   selected_center_id=hosp_profiles[0].id, selected_center_type='hospital',
                   selected_center_name='King George Hospital', status='Active')
    db.session.add(sos)

    db.session.commit()
    print("\n[OK] Seed data created successfully!")
    print("\nDemo Login Credentials:")
    print("  Admin:      admin@bloodportal.com      / Admin@1234")
    print("  Donors:     donor1-5@test.com          / Donor@1234")
    print("  Seekers:    seeker1-3@test.com         / Seeker@1234")
    print("  Hospitals:  hospital1-2@test.com       / Hospital@1234")
    print("  BloodBanks: bloodbank1-2@test.com      / BloodBank@1234")
    print("\nRun the app: python run.py")
