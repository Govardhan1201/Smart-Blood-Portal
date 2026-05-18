# 🩸 Smart Blood Donor & Emergency Response Portal
### BloodConnect — Visakhapatnam | NSRIT Hackathon Project

A full-stack healthcare platform that connects **Donors, Seekers, Hospitals, and Blood Banks** with ABO+Rh compatible donor matching, live inventory, SOS emergency alerts, multilingual support, and a FAQ chatbot.

---

## 🚀 Quick Start

### 1. Clone / Navigate to Project
```bash
cd "smart-blood-portal"
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
copy .env.example .env
# Edit .env with your settings (SECRET_KEY at minimum)
```

### 4. Seed Demo Data
```bash
python seed.py
```

### 5. Run the App
```bash
python run.py
```
Open: **http://localhost:5000**

---

## 🔑 Demo Credentials (after seed)

| Role | Email | Password |
|---|---|---|
| **Admin** | admin@bloodportal.com | Pass@1234 |
| **Donor** | donor1@test.com | Pass@1234 |
| **Seeker** | seeker1@test.com | Pass@1234 |
| **Hospital** | hospital1@test.com | Pass@1234 |
| **Blood Bank** | bloodbank1@test.com | Pass@1234 |

---

## 🧪 Run Unit Tests
```bash
pytest tests/test_matching.py -v
```

---

## 📁 Project Structure
```
smart-blood-portal/
├── app/
│   ├── __init__.py          # App factory
│   ├── config.py            # Dev/Prod config
│   ├── extensions.py        # db, login_manager, mail
│   ├── models/              # SQLAlchemy models
│   ├── routes/              # Flask Blueprints
│   ├── services/            # Matching, Notification, Chatbot, i18n
│   ├── templates/           # Jinja2 HTML templates
│   ├── static/              # CSS, JS, images, uploads
│   └── translations/        # en.json, te.json, hi.json
├── tests/                   # pytest unit tests
├── seed.py                  # Demo data seeder
├── run.py                   # Entry point
├── requirements.txt
├── .env.example
└── Procfile                 # For Render/Heroku
```

---

## 🌟 Key Features

| Feature | Details |
|---|---|
| **Role-Based Auth** | Donor, Seeker, Hospital, Blood Bank, Admin |
| **Matching Engine** | ABO+Rh compatibility + Haversine 10km radius |
| **Email Alerts** | One-click donor response links via Flask-Mail |
| **SMS Ready** | Twilio-pluggable stub in notification service |
| **SOS Emergency** | Leaflet map, one-tap hospital/blood bank alert |
| **Live Inventory** | Hospitals + Blood banks, low-stock flags |
| **Public Pages** | Donor directory + Blood bank inventory |
| **Multilingual** | English, Telugu, Hindi |
| **Chatbot** | Rule-based FAQ assistant |
| **Admin Charts** | Demand vs Supply (Chart.js) |
| **Certificates** | Printable milestone certificates every 3 donations |

---

## ⚙️ Environment Variables

| Variable | Description |
|---|---|
| `SECRET_KEY` | Flask secret key (required) |
| `DATABASE_URL` | SQLite (default) or PostgreSQL URL |
| `MAIL_USERNAME` | Gmail/SMTP username |
| `MAIL_PASSWORD` | App password |
| `MAIL_SUPPRESS_SEND` | `True` to disable emails in dev |
| `LOW_STOCK_THRESHOLD` | Units below which stock is flagged (default 5) |
| `MATCH_RADIUS_KM` | Donor search radius (default 10) |
| `DONOR_ELIGIBILITY_DAYS` | Min days between donations (default 90) |

---

## 🚢 Deploy to Render

1. Push project to GitHub
2. Create new **Web Service** on [render.com](https://render.com)
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn run:app`
5. Add environment variables from `.env.example`
6. Set `DATABASE_URL` to a PostgreSQL database URL

---

## ⚠️ Medical Disclaimer

> Uploaded health reports are for **preliminary review only**. Final donor eligibility requires formal medical screening and testing by qualified healthcare professionals. This platform does not replace clinical donor assessment procedures.

---

## 🏗️ Tech Stack

- **Backend**: Flask 3.0 + SQLAlchemy + SQLite/PostgreSQL
- **Frontend**: Bootstrap 5 + Vanilla JS + Inter Font
- **Maps**: Leaflet.js + OpenStreetMap
- **Charts**: Chart.js
- **Auth**: Flask-Login + Werkzeug password hashing
- **Email**: Flask-Mail (SMTP)
- **Distance**: Haversine formula (pure Python)
- **i18n**: Custom JSON-based translation system
