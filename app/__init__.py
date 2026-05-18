"""
Flask application factory.
All blueprints, extensions, and Jinja2 globals are registered here.
"""
import os
from flask import Flask
from app.config import config
from app.extensions import db, login_manager, mail


def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config.get(config_name, config['default']))

    # ── Init extensions ───────────────────────────────────────────
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    with app.app_context():
        # ── Import all models so SQLAlchemy registers them ────────
        from app.models import (User, DonorProfile, Donation, SeekerProfile,
                                HospitalProfile, HospitalBloodBankLink,
                                BloodBankProfile, Inventory,
                                BloodRequest, Match, Notification,
                                SOSAlert, Document)
        db.create_all()

        # ── Register blueprints ───────────────────────────────────
        from app.routes.auth import auth_bp
        from app.routes.donor import donor_bp
        from app.routes.seeker import seeker_bp
        from app.routes.hospital import hospital_bp
        from app.routes.blood_bank import blood_bank_bp
        from app.routes.admin import admin_bp
        from app.routes.public import public_bp
        from app.routes.api import api_bp
        from app.routes.notifications import notify_bp

        app.register_blueprint(auth_bp,       url_prefix='/auth')
        app.register_blueprint(donor_bp,      url_prefix='/donor')
        app.register_blueprint(seeker_bp,     url_prefix='/seeker')
        app.register_blueprint(hospital_bp,   url_prefix='/hospital')
        app.register_blueprint(blood_bank_bp, url_prefix='/bloodbank')
        app.register_blueprint(admin_bp,      url_prefix='/admin')
        app.register_blueprint(public_bp)
        app.register_blueprint(api_bp,        url_prefix='/api')
        app.register_blueprint(notify_bp,     url_prefix='/notify')

        # ── Jinja2 globals / filters ──────────────────────────────
        from app.services.i18n import get_translation, SUPPORTED_LANGUAGES

        @app.template_global()
        def t(key):
            return get_translation(key)

        app.jinja_env.globals['SUPPORTED_LANGUAGES'] = SUPPORTED_LANGUAGES

        # Ensure upload folder exists
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    return app
