"""
CriminalRecord domain model demonstrating encapsulation, composition,
and strict state-machine data integrity enforcement.
"""

from datetime import datetime

from cfis.exceptions import IllegalStateTransitionError, ValidationError
from cfis.models.enums import (
    ALLOWED_CASE_TRANSITIONS,
    CaseStatus,
    FacialRegion,
    RiskLevel,
)
from cfis.models.facial_slice import FacialSlice


class CriminalRecord:
    """
    Represents a criminal suspect dossier in the law enforcement database.

    Relationship:
        Composition (1 to 0..5) with FacialSlice: slices belonging to this
        suspect are owned by this CriminalRecord and validated against its ID.
    """

    _VALID_GENDERS = {"Male", "Female", "Other", "Unknown"}

    def __init__(
        self,
        criminal_id,
        full_name,
        age,
        gender,
        crime_category,
        risk_level=RiskLevel.MEDIUM,
        case_status=CaseStatus.OPEN,
        alias="",
        portrait_path="",
        notes="",
        created_at=None,
    ):
        self.__criminal_id = self._validate_text(criminal_id, "criminal_id")
        self.__full_name = self._validate_text(full_name, "full_name")
        self.__age = self._validate_age(age)
        self.__gender = self._validate_gender(gender)
        self.__crime_category = self._validate_text(crime_category, "crime_category")

        try:
            self.__risk_level = RiskLevel.from_value(risk_level)
            self.__case_status = CaseStatus.from_value(case_status)
        except ValueError as exc:
            raise ValidationError(str(exc))

        self.__alias = str(alias).strip() if alias else "None"
        self.__portrait_path = str(portrait_path).strip() if portrait_path else ""
        self.__notes = str(notes).strip() if notes else ""
        self.__created_at = (
            created_at
            if isinstance(created_at, str) and created_at.strip()
            else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        # Composition: dict mapping FacialRegion -> FacialSlice owned by this record
        self.__slices = {}

    @staticmethod
    def _validate_text(value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(
                "CriminalRecord field '{0}' must be a non-empty string.".format(
                    field_name
                )
            )
        return value.strip()

    @staticmethod
    def _validate_age(age):
        if not isinstance(age, int) or isinstance(age, bool) or age < 12 or age > 120:
            raise ValidationError(
                "Suspect age must be an integer between 12 and 120. Received: {0}".format(
                    age
                )
            )
        return age

    @classmethod
    def _validate_gender(cls, gender):
        if not isinstance(gender, str) or not gender.strip():
            raise ValidationError("Gender must be a non-empty string.")
        formatted = gender.strip().capitalize()
        if formatted not in cls._VALID_GENDERS:
            raise ValidationError(
                "Gender must be one of {0}. Received: '{1}'".format(
                    sorted(cls._VALID_GENDERS), gender
                )
            )
        return formatted

    # ---- Encapsulated Properties ----

    @property
    def criminal_id(self):
        return self.__criminal_id

    @property
    def full_name(self):
        return self.__full_name

    @full_name.setter
    def full_name(self, value):
        self.__full_name = self._validate_text(value, "full_name")

    @property
    def age(self):
        return self.__age

    @age.setter
    def age(self, value):
        self.__age = self._validate_age(value)

    @property
    def gender(self):
        return self.__gender

    @property
    def crime_category(self):
        return self.__crime_category

    @crime_category.setter
    def crime_category(self, value):
        self.__crime_category = self._validate_text(value, "crime_category")

    @property
    def risk_level(self):
        return self.__risk_level

    @risk_level.setter
    def risk_level(self, value):
        try:
            self.__risk_level = RiskLevel.from_value(value)
        except ValueError as exc:
            raise ValidationError(str(exc))

    @property
    def case_status(self):
        return self.__case_status

    @property
    def alias(self):
        return self.__alias

    @alias.setter
    def alias(self, value):
        self.__alias = str(value).strip() if value else "None"

    @property
    def portrait_path(self):
        return self.__portrait_path

    @portrait_path.setter
    def portrait_path(self, value):
        self.__portrait_path = self._validate_text(value, "portrait_path")

    @property
    def notes(self):
        return self.__notes

    @notes.setter
    def notes(self, value):
        self.__notes = str(value).strip() if value else ""

    @property
    def created_at(self):
        return self.__created_at

    # ---- State Machine Integrity ----

    def transition_status(self, new_status, match_confidence=None):
        """
        Safely transition case_status while enforcing legal lifecycle rules.

        Args:
            new_status (CaseStatus or str): Target case status.
            match_confidence (float, optional): Required (>= 50.0) when moving
                to CaseStatus.IDENTIFIED.

        Raises:
            IllegalStateTransitionError: If the transition is not permitted.
            ValidationError: If required match confidence is missing or too low.
        """
        try:
            target = CaseStatus.from_value(new_status)
        except ValueError as exc:
            raise ValidationError(str(exc))

        if target == self.__case_status:
            return

        allowed = ALLOWED_CASE_TRANSITIONS.get(self.__case_status, set())
        if target not in allowed:
            raise IllegalStateTransitionError(
                "Cannot transition case '{0}' from {1} to {2}.".format(
                    self.__criminal_id,
                    self.__case_status.value,
                    target.value,
                )
            )

        if target == CaseStatus.IDENTIFIED:
            if match_confidence is None or float(match_confidence) < 50.0:
                raise ValidationError(
                    "Marking case '{0}' as IDENTIFIED requires match confidence >= 50.0%.".format(
                        self.__criminal_id
                    )
                )

        self.__case_status = target

    # ---- Composition Management for FacialSlice ----

    def add_slice(self, facial_slice):
        """Attach a validated FacialSlice owned by this criminal record."""
        if not isinstance(facial_slice, FacialSlice):
            raise ValidationError("Expected a FacialSlice instance.")
        if facial_slice.criminal_id != self.__criminal_id:
            raise ValidationError(
                "Slice belongs to '{0}', cannot attach to criminal record '{1}'.".format(
                    facial_slice.criminal_id, self.__criminal_id
                )
            )
        self.__slices[facial_slice.region] = facial_slice

    def get_slice(self, region):
        """Return the FacialSlice for the requested FacialRegion, or None."""
        reg = FacialRegion.from_value(region)
        return self.__slices.get(reg)

    def get_all_slices(self):
        """Return a shallow copy dictionary of all attached slices."""
        return dict(self.__slices)

    def has_complete_slices(self):
        """Return True if all 5 anatomical facial slices are present."""
        return len(self.__slices) == len(FacialRegion.ordered_regions())

    def to_dict(self):
        """Serialize core suspect dossier attributes to a dictionary."""
        return {
            "criminal_id": self.__criminal_id,
            "full_name": self.__full_name,
            "alias": self.__alias,
            "age": self.__age,
            "gender": self.__gender,
            "crime_category": self.__crime_category,
            "risk_level": self.__risk_level.value,
            "case_status": self.__case_status.value,
            "portrait_path": self.__portrait_path,
            "notes": self.__notes,
            "created_at": self.__created_at,
            "slice_count": len(self.__slices),
        }

    def __repr__(self):
        return "CriminalRecord(criminal_id='{0}', full_name='{1}', status='{2}')".format(
            self.__criminal_id,
            self.__full_name,
            self.__case_status.value,
        )
