"""Notification response routes — one-click donor response via signed email links."""
from datetime import datetime
from flask import Blueprint, redirect, url_for, flash, request
from app.extensions import db
from app.models.request import Match
from app.services.notification import notification_service
from itsdangerous import BadSignature, SignatureExpired

notify_bp = Blueprint('notifications', __name__)


@notify_bp.route('/respond/<token>/<action>')
def respond(token, action):
    """
    One-click donor response endpoint.
    Called from the email link: /notify/respond/<signed_token>/accept|decline
    """
    try:
        data = notification_service.verify_response_token(token)
        match_id = data.get('match_id')
    except SignatureExpired:
        flash('This response link has expired (48 hours). Please contact the seeker directly.', 'warning')
        return redirect(url_for('public.home'))
    except (BadSignature, Exception):
        flash('Invalid or tampered response link.', 'danger')
        return redirect(url_for('public.home'))

    match = Match.query.get(match_id)
    if not match:
        flash('Match not found.', 'danger')
        return redirect(url_for('public.home'))

    if match.response != 'Pending':
        flash(f'You have already responded to this request: {match.response}.', 'info')
        return redirect(url_for('public.home'))

    if action == 'accept':
        match.response = 'Accepted'
        match.request.status = 'Accepted'
        match.responded_at = datetime.utcnow()
        db.session.commit()
        flash('✅ Thank you! Your response (Can Donate) has been recorded. Please contact the hospital.', 'success')
    elif action == 'decline':
        match.response = 'Declined'
        match.responded_at = datetime.utcnow()
        db.session.commit()
        flash('Response recorded. Thank you for letting us know.', 'info')
    else:
        flash('Unknown action.', 'warning')

    return redirect(url_for('public.home'))
