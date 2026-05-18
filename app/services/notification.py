"""
Notification service — email alerts with pluggable SMS support.

Architecture:
  - Email is implemented using Flask-Mail (SMTP).
  - SMS interface is STUBBED — logs to console and is ready for Twilio.
    To activate Twilio: pip install twilio, set TWILIO_* env vars, uncomment code below.
  - One-click donor response links use itsdangerous signed tokens for security.
"""
import logging
from datetime import datetime
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import current_app, url_for, render_template_string
from flask_mail import Message
from app.extensions import mail, db

logger = logging.getLogger(__name__)

# ─── Email Templates (inline for portability) ─────────────────────────────────
DONOR_ALERT_HTML = """
<div style="font-family:Inter,Arial,sans-serif;max-width:600px;margin:auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.1)">
  <div style="background:#0d9488;padding:24px;color:#fff;text-align:center">
    <h1 style="margin:0;font-size:24px">🩸 Blood Donation Request</h1>
    <p style="margin:8px 0 0;opacity:.9">Your help can save a life today</p>
  </div>
  <div style="padding:28px">
    <p style="font-size:16px;color:#1f2937">Dear <strong>{{ donor_name }}</strong>,</p>
    <p>A patient urgently needs <strong style="color:#dc2626;font-size:18px">{{ blood_type }}</strong> blood near your location.</p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0">
      <tr><td style="padding:8px;color:#6b7280">Hospital</td><td style="padding:8px;font-weight:600">{{ hospital_name }}</td></tr>
      <tr style="background:#f9fafb"><td style="padding:8px;color:#6b7280">Urgency</td><td style="padding:8px"><span style="background:{{ urgency_color }};color:#fff;padding:2px 10px;border-radius:99px;font-size:13px">{{ urgency }}</span></td></tr>
      <tr><td style="padding:8px;color:#6b7280">Units Needed</td><td style="padding:8px;font-weight:600">{{ units }} unit(s)</td></tr>
      <tr style="background:#f9fafb"><td style="padding:8px;color:#6b7280">Distance</td><td style="padding:8px">{{ distance }} km away</td></tr>
    </table>
    <div style="text-align:center;margin:24px 0">
      <a href="{{ accept_url }}" style="background:#059669;color:#fff;padding:14px 28px;border-radius:8px;text-decoration:none;font-weight:700;margin-right:12px;display:inline-block">✅ I Can Donate</a>
      <a href="{{ decline_url }}" style="background:#6b7280;color:#fff;padding:14px 28px;border-radius:8px;text-decoration:none;font-weight:700;display:inline-block">❌ Cannot Donate</a>
    </div>
    <p style="font-size:13px;color:#9ca3af;text-align:center">These links expire in 48 hours. Thank you for being a hero! 🌟</p>
  </div>
</div>
"""

SOS_ALERT_HTML = """
<div style="font-family:Inter,Arial,sans-serif;max-width:600px;margin:auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.1)">
  <div style="background:#dc2626;padding:24px;color:#fff;text-align:center">
    <h1 style="margin:0;font-size:26px">🚨 SOS EMERGENCY ALERT</h1>
    <p style="margin:8px 0 0;font-size:14px">Immediate action required</p>
  </div>
  <div style="padding:28px">
    <p style="font-size:16px">A patient has triggered an emergency SOS and selected your facility.</p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0">
      <tr><td style="padding:8px;color:#6b7280">Patient Name</td><td style="padding:8px;font-weight:600">{{ patient_name }}</td></tr>
      <tr style="background:#f9fafb"><td style="padding:8px;color:#6b7280">Blood Group</td><td style="padding:8px;font-weight:600;color:#dc2626">{{ blood_type }}</td></tr>
      <tr><td style="padding:8px;color:#6b7280">Location</td><td style="padding:8px">{{ lat }}, {{ lon }}</td></tr>
      <tr style="background:#f9fafb"><td style="padding:8px;color:#6b7280">Time</td><td style="padding:8px">{{ time }}</td></tr>
    </table>
    <p style="font-size:13px;color:#6b7280">Please prepare to assist immediately. Log in to the portal for more details.</p>
  </div>
</div>
"""


class NotificationService:
    """
    Centralised notification service.
    - Email: implemented via Flask-Mail.
    - SMS: stubbed (Twilio-ready, see send_sms method).
    """

    def _get_serializer(self):
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'])

    def generate_response_token(self, match_id: int) -> str:
        """Creates a signed, timed token encoding the match ID."""
        s = self._get_serializer()
        return s.dumps({'match_id': match_id}, salt='donor-response')

    def verify_response_token(self, token: str, max_age: int = 172800):
        """
        Verifies and decodes a response token.
        max_age: 172800 seconds = 48 hours.
        Returns dict with match_id or raises exception.
        """
        s = self._get_serializer()
        return s.loads(token, salt='donor-response', max_age=max_age)

    def send_donor_alert(self, match, request, donor_user) -> bool:
        """
        Sends an email alert to a matched donor with one-click response links.

        Args:
            match: Match ORM object
            request: BloodRequest ORM object
            donor_user: User ORM object for the donor

        Returns:
            True if sent successfully, False on failure.
        """
        try:
            token = self.generate_response_token(match.id)
            accept_url = url_for('notifications.respond', token=token, action='accept', _external=True)
            decline_url = url_for('notifications.respond', token=token, action='decline', _external=True)

            urgency_colors = {'Normal': '#059669', 'Urgent': '#d97706', 'Critical': '#dc2626'}
            body = render_template_string(
                DONOR_ALERT_HTML,
                donor_name=donor_user.full_name,
                blood_type=request.blood_type,
                hospital_name=request.hospital_name or 'Not specified',
                urgency=request.urgency,
                urgency_color=urgency_colors.get(request.urgency, '#6b7280'),
                units=request.units_needed,
                distance=round(match.distance_km, 1) if match.distance_km else '?',
                accept_url=accept_url,
                decline_url=decline_url,
            )

            msg = Message(
                subject=f"🩸 [{request.urgency}] Blood Donation Request — {request.blood_type}",
                recipients=[donor_user.email],
                html=body,
            )
            mail.send(msg)

            # Update match notification timestamp
            match.notified_at = datetime.utcnow()
            db.session.commit()

            logger.info(f"Donor alert sent to {donor_user.email} for match #{match.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to send donor alert to {donor_user.email}: {e}")
            return False

    def send_sos_alert(self, sos_alert, center_email: str, center_name: str) -> bool:
        """
        Sends an emergency SOS alert email to the selected hospital/blood bank.
        """
        try:
            user = sos_alert.user
            blood_type = f"{sos_alert.blood_group or '?'}{sos_alert.rh_factor or ''}"

            body = render_template_string(
                SOS_ALERT_HTML,
                patient_name=user.full_name,
                blood_type=blood_type,
                lat=round(sos_alert.latitude, 4),
                lon=round(sos_alert.longitude, 4),
                time=sos_alert.created_at.strftime('%d %b %Y, %H:%M UTC'),
            )

            msg = Message(
                subject=f"🚨 SOS EMERGENCY — {user.full_name} needs immediate assistance",
                recipients=[center_email],
                html=body,
            )
            mail.send(msg)
            logger.info(f"SOS alert sent to {center_email} for SOS #{sos_alert.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to send SOS alert: {e}")
            return False

    def send_sms(self, phone: str, message: str) -> bool:
        """
        SMS notification — currently STUBBED.
        Logs the message to console.

        To activate Twilio:
          1. pip install twilio
          2. Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER in .env
          3. Uncomment the Twilio block below.
        """
        logger.info(f"[SMS STUB] To: {phone} | Message: {message}")

        # ── Twilio integration (uncomment to activate) ──────────────────────
        # from twilio.rest import Client
        # sid   = current_app.config.get('TWILIO_ACCOUNT_SID')
        # token = current_app.config.get('TWILIO_AUTH_TOKEN')
        # from_number = current_app.config.get('TWILIO_FROM_NUMBER')
        # if sid and token and from_number:
        #     client = Client(sid, token)
        #     client.messages.create(body=message, from_=from_number, to=phone)
        #     return True
        # ─────────────────────────────────────────────────────────────────────

        return False  # SMS not yet implemented


# Module-level singleton
notification_service = NotificationService()
