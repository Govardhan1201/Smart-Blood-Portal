"""
Blood compatibility matching engine.

Implements ABO + Rh compatibility rules, Haversine distance calculation,
donor eligibility checks, and ranked donor selection.

This module is intentionally kept pure (no Flask context) so it can be
unit-tested independently. See tests/test_matching.py.
"""
import math
from datetime import date, timedelta
from typing import List, Tuple

# ─── ABO + Rh Compatibility Matrix ────────────────────────────────────────────
# Key = recipient blood type  →  Value = list of donor blood types that can donate
# Medical source: standard ABO/Rh compatibility chart.
COMPATIBLE_DONORS = {
    'O-':  ['O-'],
    'O+':  ['O-', 'O+'],
    'A-':  ['O-', 'A-'],
    'A+':  ['O-', 'O+', 'A-', 'A+'],
    'B-':  ['O-', 'B-'],
    'B+':  ['O-', 'O+', 'B-', 'B+'],
    'AB-': ['O-', 'A-', 'B-', 'AB-'],
    'AB+': ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+'],  # Universal recipient
}


def get_compatible_donor_types(recipient_blood_type: str) -> List[str]:
    """
    Returns a list of blood types that can donate to the given recipient type.

    Args:
        recipient_blood_type: e.g. 'A+', 'O-', 'AB+'

    Returns:
        List of compatible donor blood types.

    Raises:
        ValueError: if recipient_blood_type is not recognised.
    """
    if recipient_blood_type not in COMPATIBLE_DONORS:
        raise ValueError(f"Unknown blood type: {recipient_blood_type}")
    return COMPATIBLE_DONORS[recipient_blood_type]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculates the great-circle distance between two points on Earth (km).
    Uses the Haversine formula.

    Args:
        lat1, lon1: Latitude and longitude of point 1 (decimal degrees)
        lat2, lon2: Latitude and longitude of point 2 (decimal degrees)

    Returns:
        Distance in kilometres (float).
    """
    R = 6371.0  # Earth's mean radius in km
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


def is_donor_eligible(last_donation_date, eligibility_days: int = 90) -> bool:
    """
    Checks if a donor is eligible based on their last donation date.

    Args:
        last_donation_date: date object or None (never donated → eligible)
        eligibility_days: minimum days since last donation (default 90)

    Returns:
        True if eligible, False otherwise.
    """
    if last_donation_date is None:
        return True
    delta = (date.today() - last_donation_date).days
    return delta >= eligibility_days


def find_matched_donors(
    request_blood_group: str,
    request_rh_factor: str,
    request_lat: float,
    request_lon: float,
    all_donors,          # list of DonorProfile objects
    radius_km: float = 10.0,
    eligibility_days: int = 90,
    max_results: int = 20,
) -> List[Tuple]:
    """
    Core matching algorithm — filters and ranks donors for a blood request.

    Steps:
      1. Collect compatible blood types for the recipient.
      2. Filter donors by blood type compatibility.
      3. Filter donors within radius_km.
      4. Filter donors eligible (last donation > eligibility_days ago).
      5. Filter only active donors (availability != 'Not Available').
      6. Sort by: Available first, then distance ASC, then oldest donation first.
      7. Return top max_results as (donor, distance_km) tuples.

    Args:
        request_blood_group: e.g. 'A'
        request_rh_factor: '+' or '-'
        request_lat / request_lon: location of the blood request
        all_donors: list of DonorProfile ORM objects
        radius_km: search radius in kilometres
        eligibility_days: minimum days since last donation
        max_results: maximum number of donors to return

    Returns:
        List of (DonorProfile, distance_km) tuples, sorted by priority.
    """
    recipient_type = f"{request_blood_group}{request_rh_factor}"
    try:
        compatible_types = get_compatible_donor_types(recipient_type)
    except ValueError:
        return []

    candidates = []

    for donor in all_donors:
        # Skip inactive donors
        if not donor.user.is_active:
            continue
        if donor.availability == 'Not Available':
            continue

        # Check blood type compatibility
        donor_type = f"{donor.blood_group}{donor.rh_factor}"
        if donor_type not in compatible_types:
            continue

        # Skip donors without location data
        if donor.latitude is None or donor.longitude is None:
            continue

        # Distance filter
        dist = haversine_km(request_lat, request_lon, donor.latitude, donor.longitude)
        if dist > radius_km:
            continue

        # Eligibility filter
        if not is_donor_eligible(donor.last_donation_date, eligibility_days):
            continue

        candidates.append((donor, dist))

    # Ranking: Available donors first, then by distance ASC, then by last donation (oldest first)
    def sort_key(item):
        donor, dist = item
        availability_order = 0 if donor.availability == 'Available' else 1
        last_don = donor.last_donation_date or date(2000, 1, 1)  # Never donated → highest priority
        return (availability_order, dist, last_don)

    candidates.sort(key=sort_key)
    return candidates[:max_results]
