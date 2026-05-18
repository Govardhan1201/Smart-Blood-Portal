"""API routes — JSON endpoints for AJAX, chatbot, maps."""
from flask import Blueprint, jsonify, request, session
from app.models.donor import DonorProfile
from app.models.blood_bank import BloodBankProfile, Inventory
from app.models.hospital import HospitalProfile
from app.models.request import BloodRequest
from app.services.chatbot import get_chatbot_response
from app.services.matching import haversine_km

api_bp = Blueprint('api', __name__)


@api_bp.route('/chatbot', methods=['POST'])
def chatbot():
    data = request.get_json(force=True) or {}
    msg  = data.get('message', '').strip()
    response = get_chatbot_response(msg)
    return jsonify({'response': response})


@api_bp.route('/donors/nearby')
def donors_nearby():
    """Returns donor map markers as GeoJSON."""
    features = []
    donors = DonorProfile.query.all()
    for d in donors:
        if d.latitude and d.longitude and d.availability != 'Not Available':
            features.append({
                'type': 'Feature',
                'geometry': {'type': 'Point', 'coordinates': [d.longitude, d.latitude]},
                'properties': {
                    'name': d.user.full_name if d.user else 'Donor',
                    'blood_type': d.blood_type,
                    'availability': d.availability,
                }
            })
    return jsonify({'type': 'FeatureCollection', 'features': features})


@api_bp.route('/inventory/public')
def inventory_public():
    """Returns public blood bank inventory as JSON."""
    bg = request.args.get('blood_group', '')
    rh = request.args.get('rh_factor', '')
    q  = Inventory.query.filter_by(owner_type='blood_bank')
    if bg: q = q.filter(Inventory.blood_group == bg)
    if rh: q = q.filter(Inventory.rh_factor == rh)
    items = q.all()
    result = []
    for i in items:
        bb = BloodBankProfile.query.get(i.owner_id)
        if bb and bb.is_public:
            result.append({
                'bank': bb.bank_name, 'city': bb.city,
                'blood_type': i.blood_type,
                'units': i.units_available,
                'low_stock': i.is_low_stock,
                'phone': bb.contact_phone,
            })
    return jsonify(result)


@api_bp.route('/sos/centers')
def sos_centers():
    """Returns nearby hospitals and blood banks as JSON for SOS map."""
    try:
        lat = float(request.args.get('lat', 17.6868))
        lon = float(request.args.get('lon', 83.2185))
    except ValueError:
        lat, lon = 17.6868, 83.2185

    centers = []
    for hp in HospitalProfile.query.all():
        if hp.latitude and hp.longitude:
            dist = haversine_km(lat, lon, hp.latitude, hp.longitude)
            centers.append({
                'id': hp.id, 'type': 'hospital',
                'name': hp.hospital_name, 'city': hp.city or '',
                'phone': hp.contact_phone or '', 'whatsapp': hp.whatsapp or '',
                'lat': hp.latitude, 'lon': hp.longitude, 'dist': round(dist, 2),
            })
    for bb in BloodBankProfile.query.filter_by(is_public=True).all():
        if bb.latitude and bb.longitude:
            dist = haversine_km(lat, lon, bb.latitude, bb.longitude)
            centers.append({
                'id': bb.id, 'type': 'blood_bank',
                'name': bb.bank_name, 'city': bb.city or '',
                'phone': bb.contact_phone or '', 'whatsapp': bb.whatsapp or '',
                'lat': bb.latitude, 'lon': bb.longitude, 'dist': round(dist, 2),
            })
    centers.sort(key=lambda x: x['dist'])
    return jsonify(centers[:20])


@api_bp.route('/requests/status/<int:req_id>')
def request_status(req_id):
    """Polls request/match status for seeker dashboard live updates."""
    req = BloodRequest.query.get_or_404(req_id)
    from app.models.request import Match
    matches = Match.query.filter_by(request_id=req_id).all()
    accepted = [m for m in matches if m.response == 'Accepted']
    return jsonify({
        'status': req.status,
        'matched': len(matches),
        'accepted': len(accepted),
        'pending': len([m for m in matches if m.response == 'Pending']),
    })
