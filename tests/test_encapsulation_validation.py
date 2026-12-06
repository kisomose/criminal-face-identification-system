"""
Unit tests for OOP Milestone 2 (Encapsulation & Abstraction) and Milestone 5
(Data Integrity & Validation).
"""

import pytest

from cfis.exceptions import IllegalStateTransitionError, ValidationError
from cfis.models.composite import FaceComposite, MatchResult
from cfis.models.criminal_record import CriminalRecord
from cfis.models.enums import CaseStatus, FacialRegion, RiskLevel
from cfis.models.facial_slice import FacialSlice
from cfis.models.user import Administrator, Operator, User, Witness


def test_abstract_user_cannot_be_instantiated():
    """Verify Abstraction: User(ABC) enforces subclass implementation."""
    with pytest.raises(TypeError):
        User(user_id="USR-X", username="abstract", full_name="Abstract User", password="password123")


def test_user_encapsulation_hides_private_attributes():
    """Verify private attributes are name-mangled and password is never stored in plaintext."""
    admin = Administrator(
        user_id="USR-01",
        username="ChiefAdmin",
        full_name="Kisomose Tonny",
        password="mysecretpassword",
        clearance_level=5,
    )
    assert admin.username == "chiefadmin"
    assert not hasattr(admin, "password")
    assert admin.password_hash != "mysecretpassword"
    assert admin.verify_password("mysecretpassword") is True
    assert admin.verify_password("wrongpass") is False
    assert "password_hash" not in admin.to_summary_dict()


def test_user_validation_rejects_invalid_inputs():
    """Verify strict validation prevents empty names, bad usernames, short passwords."""
    with pytest.raises(ValidationError):
        Operator(user_id="", username="validuser", full_name="John Doe", password="password123")
    with pytest.raises(ValidationError):
        Operator(user_id="USR-1", username="ab", full_name="John Doe", password="password123")
    with pytest.raises(ValidationError):
        Operator(user_id="USR-1", username="validuser", full_name="   ", password="password123")
    with pytest.raises(ValidationError):
        Operator(user_id="USR-1", username="validuser", full_name="John Doe", password="123")
    with pytest.raises(ValidationError):
        Administrator(
            user_id="USR-2",
            username="admin2",
            full_name="Bad Clearance",
            password="password123",
            clearance_level=9,
        )


def test_criminal_record_validation_and_state_machine():
    """Verify age bounds, empty name guards, and strict CaseStatus transitions."""
    with pytest.raises(ValidationError):
        CriminalRecord(
            criminal_id="CRM-BAD",
            full_name="",
            age=30,
            gender="Male",
            crime_category="Theft",
        )
    with pytest.raises(ValidationError):
        CriminalRecord(
            criminal_id="CRM-BAD",
            full_name="Negative Age",
            age=-5,
            gender="Male",
            crime_category="Theft",
        )
    with pytest.raises(ValidationError):
        CriminalRecord(
            criminal_id="CRM-BAD",
            full_name="Bad Gender",
            age=25,
            gender="Alien",
            crime_category="Theft",
        )

    rec = CriminalRecord(
        criminal_id="CRM-100",
        full_name="Test Suspect",
        age=33,
        gender="Male",
        crime_category="Robbery",
        risk_level=RiskLevel.HIGH,
        case_status=CaseStatus.OPEN,
    )

    # Illegal direct jump OPEN -> ARCHIVED
    with pytest.raises(IllegalStateTransitionError):
        rec.transition_status(CaseStatus.ARCHIVED)

    # Legal OPEN -> UNDER_INVESTIGATION
    rec.transition_status(CaseStatus.UNDER_INVESTIGATION)
    assert rec.case_status == CaseStatus.UNDER_INVESTIGATION

    # Illegal IDENTIFIED without sufficient match confidence
    with pytest.raises(ValidationError):
        rec.transition_status(CaseStatus.IDENTIFIED, match_confidence=35.0)

    # Legal IDENTIFIED with >= 50% confidence
    rec.transition_status(CaseStatus.IDENTIFIED, match_confidence=96.5)
    assert rec.case_status == CaseStatus.IDENTIFIED

    # Legal IDENTIFIED -> CLOSED -> ARCHIVED
    rec.transition_status(CaseStatus.CLOSED)
    rec.transition_status(CaseStatus.ARCHIVED)
    assert rec.case_status == CaseStatus.ARCHIVED

    # Terminal ARCHIVED cannot transition back to OPEN
    with pytest.raises(IllegalStateTransitionError):
        rec.transition_status(CaseStatus.OPEN)


def test_facial_slice_and_composite_integrity():
    """Verify FacialSlice bounds validation and region/ownership mismatch guards."""
    with pytest.raises(ValidationError):
        FacialSlice(
            slice_id="SL-1",
            criminal_id="CRM-1",
            region=FacialRegion.NOSE,
            image_path="nose.png",
            width=-10,
            height=50,
            y_start_ratio=0.4,
            y_end_ratio=0.6,
        )
    with pytest.raises(ValidationError):
        FacialSlice(
            slice_id="SL-2",
            criminal_id="CRM-1",
            region=FacialRegion.NOSE,
            image_path="nose.png",
            width=300,
            height=50,
            y_start_ratio=0.8,
            y_end_ratio=0.5,
        )

    nose_slice = FacialSlice(
        slice_id="CRM-1_nose",
        criminal_id="CRM-1",
        region=FacialRegion.NOSE,
        image_path="nose.png",
        width=300,
        height=68,
        y_start_ratio=0.46,
        y_end_ratio=0.65,
    )

    # CriminalRecord composition rejects a slice owned by a different criminal_id
    other_rec = CriminalRecord(
        criminal_id="CRM-2",
        full_name="Other Suspect",
        age=28,
        gender="Female",
        crime_category="Fraud",
    )
    with pytest.raises(ValidationError):
        other_rec.add_slice(nose_slice)

    # FaceComposite rejects placing a nose slice into the eyes slot
    comp = FaceComposite(composite_id="CMP-1", created_by_user_id="USR-1")
    with pytest.raises(ValidationError):
        comp.set_slice(FacialRegion.EYES_EYEBROWS, nose_slice)


def test_match_result_percentage_bounds():
    """Verify MatchResult refuses out-of-range scores (<0 or >100)."""
    with pytest.raises(ValidationError):
        MatchResult(
            criminal_id="CRM-1",
            suspect_name="John",
            overall_score=105.0,
            region_scores={FacialRegion.NOSE: 90.0},
            matcher_name="TestMatcher",
        )
    with pytest.raises(ValidationError):
        MatchResult(
            criminal_id="CRM-1",
            suspect_name="John",
            overall_score=-2.0,
            region_scores={FacialRegion.NOSE: 90.0},
            matcher_name="TestMatcher",
        )
