"""
Domain enumerations and state-transition integrity rules for CFIS.
"""

from enum import Enum


class FacialRegion(Enum):
    """Anatomical horizontal facial slices used for segmentation and assembly."""

    HAIR_FOREHEAD = "hair_forehead"
    EYES_EYEBROWS = "eyes_eyebrows"
    NOSE = "nose"
    LIPS_MOUTH = "lips_mouth"
    JAW_CHIN = "jaw_chin"

    @classmethod
    def ordered_regions(cls):
        """Return all facial regions in top-to-bottom anatomical order."""
        return [
            cls.HAIR_FOREHEAD,
            cls.EYES_EYEBROWS,
            cls.NOSE,
            cls.LIPS_MOUTH,
            cls.JAW_CHIN,
        ]

    @classmethod
    def from_value(cls, value):
        """Convert a string or FacialRegion instance into a FacialRegion enum."""
        if isinstance(value, cls):
            return value
        normalized = str(value).strip().lower()
        for member in cls:
            if member.value == normalized or member.name.lower() == normalized:
                return member
        raise ValueError("Unsupported facial region: {0}".format(value))

    def display_label(self):
        """Return a clean human-readable label for GUI and reports."""
        labels = {
            FacialRegion.HAIR_FOREHEAD: "Hair & Forehead",
            FacialRegion.EYES_EYEBROWS: "Eyes & Eyebrows",
            FacialRegion.NOSE: "Nose Bridge & Tip",
            FacialRegion.LIPS_MOUTH: "Lips & Mouth",
            FacialRegion.JAW_CHIN: "Jawline & Chin",
        }
        return labels[self]


class CaseStatus(Enum):
    """Lifecycle states for a criminal investigation record."""

    OPEN = "OPEN"
    UNDER_INVESTIGATION = "UNDER_INVESTIGATION"
    IDENTIFIED = "IDENTIFIED"
    CLOSED = "CLOSED"
    ARCHIVED = "ARCHIVED"

    @classmethod
    def from_value(cls, value):
        """Convert a string or CaseStatus into a CaseStatus enum."""
        if isinstance(value, cls):
            return value
        normalized = str(value).strip().upper()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError("Unsupported case status: {0}".format(value))


# Enforces data integrity by defining strictly valid case lifecycle transitions.
ALLOWED_CASE_TRANSITIONS = {
    CaseStatus.OPEN: {CaseStatus.UNDER_INVESTIGATION, CaseStatus.CLOSED},
    CaseStatus.UNDER_INVESTIGATION: {CaseStatus.IDENTIFIED, CaseStatus.CLOSED},
    CaseStatus.IDENTIFIED: {CaseStatus.CLOSED, CaseStatus.UNDER_INVESTIGATION},
    CaseStatus.CLOSED: {CaseStatus.ARCHIVED, CaseStatus.UNDER_INVESTIGATION},
    CaseStatus.ARCHIVED: set(),
}


class RiskLevel(Enum):
    """Risk classification for criminal suspects."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

    @classmethod
    def from_value(cls, value):
        """Convert a string or RiskLevel into a RiskLevel enum."""
        if isinstance(value, cls):
            return value
        normalized = str(value).strip().upper()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError("Unsupported risk level: {0}".format(value))


class ActionPermission(Enum):
    """Fine-grained actions controlled via polymorphic user role classes."""

    MANAGE_USERS = "manage_users"
    VIEW_AUDIT_LOGS = "view_audit_logs"
    REGISTER_CRIMINAL = "register_criminal"
    EDIT_CRIMINAL = "edit_criminal"
    DELETE_CRIMINAL = "delete_criminal"
    SLICE_PORTRAIT = "slice_portrait"
    VIEW_CRIMINAL_RECORDS = "view_criminal_records"
    ASSEMBLE_COMPOSITE = "assemble_composite"
    RUN_MATCHING = "run_matching"
    EXPORT_REPORTS = "export_reports"
    VIEW_ANALYTICS = "view_analytics"


class MatchConfidenceTier(Enum):
    """Interpretive confidence tiers derived from similarity match percentages."""

    CRITICAL_MATCH = "CRITICAL MATCH"
    HIGH_MATCH = "HIGH MATCH"
    MODERATE_MATCH = "MODERATE MATCH"
    LOW_MATCH = "LOW MATCH"

    @classmethod
    def classify(cls, score_percentage):
        """Classify a 0-100 similarity score into an investigative tier."""
        if score_percentage >= 90.0:
            return cls.CRITICAL_MATCH
        if score_percentage >= 75.0:
            return cls.HIGH_MATCH
        if score_percentage >= 55.0:
            return cls.MODERATE_MATCH
        return cls.LOW_MATCH
