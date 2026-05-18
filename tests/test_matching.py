"""
Unit tests for blood compatibility matching engine.
These tests verify ABO+Rh rules, Haversine accuracy, and eligibility logic.
Run with: pytest tests/test_matching.py -v
"""
import pytest
from datetime import date, timedelta
from app.services.matching import (
    get_compatible_donor_types,
    haversine_km,
    is_donor_eligible,
    COMPATIBLE_DONORS,
)


class TestABOCompatibility:
    """Test ABO + Rh compatibility matrix."""

    def test_o_negative_is_universal_donor(self):
        """O- can donate to ALL blood types."""
        all_types = ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+']
        for recipient in all_types:
            compatible = get_compatible_donor_types(recipient)
            assert 'O-' in compatible, f"O- should be able to donate to {recipient}"

    def test_ab_positive_is_universal_recipient(self):
        """AB+ can receive from ALL blood types."""
        all_types = ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+']
        compatible = get_compatible_donor_types('AB+')
        assert set(compatible) == set(all_types)

    def test_o_negative_recipient_only_accepts_o_negative(self):
        compatible = get_compatible_donor_types('O-')
        assert compatible == ['O-']

    def test_a_positive_compatible_donors(self):
        compatible = get_compatible_donor_types('A+')
        assert set(compatible) == {'O-', 'O+', 'A-', 'A+'}

    def test_a_negative_compatible_donors(self):
        compatible = get_compatible_donor_types('A-')
        assert set(compatible) == {'O-', 'A-'}

    def test_b_positive_compatible_donors(self):
        compatible = get_compatible_donor_types('B+')
        assert set(compatible) == {'O-', 'O+', 'B-', 'B+'}

    def test_b_negative_compatible_donors(self):
        compatible = get_compatible_donor_types('B-')
        assert set(compatible) == {'O-', 'B-'}

    def test_ab_negative_compatible_donors(self):
        compatible = get_compatible_donor_types('AB-')
        assert set(compatible) == {'O-', 'A-', 'B-', 'AB-'}

    def test_o_positive_compatible_donors(self):
        compatible = get_compatible_donor_types('O+')
        assert set(compatible) == {'O-', 'O+'}

    def test_invalid_blood_type_raises_error(self):
        with pytest.raises(ValueError):
            get_compatible_donor_types('X+')

    def test_all_8_blood_types_covered(self):
        """Ensure all 8 standard blood types are in the matrix."""
        expected = {'O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+'}
        assert set(COMPATIBLE_DONORS.keys()) == expected

    def test_incompatible_types_excluded(self):
        """A+ donor should NOT be able to donate to O+ recipient."""
        compatible = get_compatible_donor_types('O+')
        assert 'A+' not in compatible
        assert 'B+' not in compatible
        assert 'AB+' not in compatible


class TestHaversine:
    """Test Haversine distance formula."""

    def test_same_point_is_zero(self):
        dist = haversine_km(17.6868, 83.2185, 17.6868, 83.2185)
        assert dist == pytest.approx(0.0, abs=0.001)

    def test_visakhapatnam_to_hyderabad(self):
        """Straight-line Haversine distance Vizag -> Hyderabad (~500 km)."""
        dist = haversine_km(17.6868, 83.2185, 17.3850, 78.4867)
        assert 450 <= dist <= 620, f"Expected 450-620km, got {dist:.1f}km"

    def test_short_distance(self):
        """Two points ~1km apart in Vizag"""
        dist = haversine_km(17.6868, 83.2185, 17.6958, 83.2185)
        assert 0.5 <= dist <= 2.0

    def test_symmetry(self):
        """Distance A→B should equal B→A"""
        d1 = haversine_km(17.6868, 83.2185, 17.7000, 83.2500)
        d2 = haversine_km(17.7000, 83.2500, 17.6868, 83.2185)
        assert d1 == pytest.approx(d2, rel=0.001)

    def test_within_10km_radius(self):
        """Point within 10km radius should return dist < 10"""
        dist = haversine_km(17.6868, 83.2185, 17.7200, 83.2800)
        assert dist < 10


class TestDonorEligibility:
    """Test donor eligibility based on last donation date."""

    def test_never_donated_is_eligible(self):
        assert is_donor_eligible(None) is True

    def test_donated_today_is_not_eligible(self):
        assert is_donor_eligible(date.today()) is False

    def test_donated_89_days_ago_not_eligible(self):
        last_don = date.today() - timedelta(days=89)
        assert is_donor_eligible(last_don) is False

    def test_donated_exactly_90_days_ago_is_eligible(self):
        last_don = date.today() - timedelta(days=90)
        assert is_donor_eligible(last_don) is True

    def test_donated_over_90_days_ago_is_eligible(self):
        last_don = date.today() - timedelta(days=180)
        assert is_donor_eligible(last_don) is True

    def test_custom_eligibility_days(self):
        last_don = date.today() - timedelta(days=56)
        assert is_donor_eligible(last_don, eligibility_days=56) is True
        assert is_donor_eligible(last_don, eligibility_days=57) is False
