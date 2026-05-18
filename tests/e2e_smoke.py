"""Quick end-to-end HTTP smoke test for all new features."""
import requests, sys

base = 'http://127.0.0.1:5000'
results = []

def chk(name, ok):
    results.append((name, ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}")

def login(email, pwd):
    s = requests.Session()
    s.post(base + '/auth/login',
           data={'email': email, 'password': pwd}, allow_redirects=True)
    return s

print("\n--- PUBLIC / GUEST CHECKS ---")
r = requests.get(base + '/')
chk('Home 200', r.status_code == 200)
chk('Home: Leaflet map section', 'homeMap' in r.text)
chk('Home: no role nav for guest', 'role-nav-' not in r.text)
chk('Home: public SOS link shown', 'SOS Emergency' in r.text)

r = requests.get(base + '/api/map-centers')
chk('Map API returns 200', r.status_code == 200)
chk('Map API returns list', isinstance(r.json(), list))

r = requests.get(base + '/auth/signup')
chk('Signup 200', r.status_code == 200)
chk('Signup: facility toggle fields', 'facilityFields' in r.text)
chk('Signup: inventory input fields', 'inv_Opos' in r.text)
chk('Signup: hospital facilities checkboxes', 'facilities' in r.text)

print("\n--- SOS FLOAT FIX ---")
s = login('seeker1@test.com', 'Seeker@1234')
r = s.post(base + '/sos',
           data={'latitude': '', 'longitude': '', 'blood_group': 'O', 'rh_factor': '+'},
           allow_redirects=True)
chk('SOS: empty lat/lon no ValueError (not 500)', r.status_code != 500)
s.get(base + '/auth/logout')

print("\n--- DONOR NAVBAR ---")
s = login('donor1@test.com', 'Donor@1234')
r = s.get(base + '/donor/dashboard', allow_redirects=True)
chk('Donor dashboard 200', r.status_code == 200)
chk('Donor nav: role-nav-donor shown', 'role-nav-donor' in r.text)
chk('Donor nav: SOS removed', 'role-link-sos' not in r.text)
chk('Donor nav: Find Blood removed', 'Find Blood' not in r.text)
s.get(base + '/auth/logout')

print("\n--- SEEKER REQUEST FORM ---")
s = login('seeker1@test.com', 'Seeker@1234')
r = s.get(base + '/seeker/request/new', allow_redirects=True)
chk('Seeker /seeker/request/new 200', r.status_code == 200)
chk('Seeker form: For Myself radio', 'for_self' in r.text)
chk('Seeker form: For Friend radio', 'for_friend' in r.text)
chk('Seeker form: SOS banner present', 'SOS Alert' in r.text)
chk('Seeker form: patient fields (friend)', 'friendDetails' in r.text)
s.get(base + '/auth/logout')

print("\n--- ALL ROLE DASHBOARDS ---")
roles = [
    ('Admin',      'admin@bloodportal.com',  'Admin@1234',    '/admin/dashboard'),
    ('Donor',      'donor1@test.com',        'Donor@1234',    '/donor/dashboard'),
    ('Seeker',     'seeker1@test.com',       'Seeker@1234',   '/seeker/dashboard'),
    ('Hospital',   'hospital1@test.com',     'Hospital@1234', '/hospital/dashboard'),
    ('Blood Bank', 'bloodbank1@test.com',    'BloodBank@1234','/bloodbank/dashboard'),
]
for role, email, pwd, url in roles:
    s = login(email, pwd)
    r = s.get(base + url, allow_redirects=True)
    chk(f'{role} dashboard 200', r.status_code == 200)
    s.get(base + '/auth/logout')

print("\n--- ABOUT DONATION ---")
r = requests.get(base + '/donate')
chk('About Donation 200', r.status_code == 200)
chk('About Donation: 3 tabs', all(t in r.text for t in ['#science', '#guidelines', '#funfacts']))
chk('About Donation: no system tab', 'role-nav-bloodbank' not in r.text)

passed = sum(1 for _, ok in results if ok)
total  = len(results)
print(f"\n{'='*45}")
print(f"  RESULT: {passed}/{total} checks passed")
print(f"{'='*45}\n")
sys.exit(0 if passed == total else 1)
