"""
Core domain models package for the Criminal Face Identification System.
"""

from cfis.models.enums import (
    ActionPermission,
    ALLOWED_CASE_TRANSITIONS,
    CaseStatus,
    FacialRegion,
    MatchConfidenceTier,
    RiskLevel,
)
from cfis.models.user import Administrator, Operator, User, Witness
from cfis.models.facial_slice import FacialSlice
from cfis.models.criminal_record import CriminalRecord
from cfis.models.composite import FaceComposite, MatchResult

__all__ = [
    "ActionPermission",
    "ALLOWED_CASE_TRANSITIONS",
    "CaseStatus",
    "FacialRegion",
    "MatchConfidenceTier",
    "RiskLevel",
    "User",
    "Administrator",
    "Operator",
    "Witness",
    "FacialSlice",
    "CriminalRecord",
    "FaceComposite",
    "MatchResult",
]
