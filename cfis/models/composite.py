"""
FaceComposite and MatchResult domain models.

FaceComposite demonstrates Aggregation (holds references to FacialSlice objects
selected by an eyewitness; slices exist independently of the composite).
MatchResult encapsulates algorithmic similarity scoring results with strict
numeric bounds validation (0.0 to 100.0).
"""

from datetime import datetime

from cfis.exceptions import ValidationError
from cfis.models.enums import FacialRegion, MatchConfidenceTier
from cfis.models.facial_slice import FacialSlice


class FaceComposite:
    """
    Represents an eyewitness-reconstructed suspect face assembled from
    selected FacialSlice objects across the 5 facial regions.
    """

    def __init__(
        self,
        composite_id,
        created_by_user_id,
        case_reference="CASE-GENERAL",
        selected_slices=None,
        merged_image_path="",
        created_at=None,
    ):
        self.__composite_id = self._validate_text(composite_id, "composite_id")
        self.__created_by_user_id = self._validate_text(
            created_by_user_id, "created_by_user_id"
        )
        self.__case_reference = self._validate_text(case_reference, "case_reference")
        self.__merged_image_path = (
            str(merged_image_path).strip() if merged_image_path else ""
        )
        self.__created_at = (
            created_at
            if isinstance(created_at, str) and created_at.strip()
            else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        self.__selected_slices = {}

        if selected_slices:
            for region_key, slice_obj in selected_slices.items():
                self.set_slice(region_key, slice_obj)

    @staticmethod
    def _validate_text(value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(
                "FaceComposite field '{0}' must be a non-empty string.".format(
                    field_name
                )
            )
        return value.strip()

    @property
    def composite_id(self):
        return self.__composite_id

    @property
    def created_by_user_id(self):
        return self.__created_by_user_id

    @property
    def case_reference(self):
        return self.__case_reference

    @property
    def merged_image_path(self):
        return self.__merged_image_path

    @merged_image_path.setter
    def merged_image_path(self, value):
        self.__merged_image_path = self._validate_text(value, "merged_image_path")

    @property
    def created_at(self):
        return self.__created_at

    def set_slice(self, region, facial_slice):
        """Select a FacialSlice for a specific anatomical region."""
        if not isinstance(facial_slice, FacialSlice):
            raise ValidationError("Expected a FacialSlice instance.")
        target_region = FacialRegion.from_value(region)
        if facial_slice.region != target_region:
            raise ValidationError(
                "Region mismatch: slice is '{0}' but assigned slot is '{1}'.".format(
                    facial_slice.region.value, target_region.value
                )
            )
        self.__selected_slices[target_region] = facial_slice

    def get_slice(self, region):
        """Return the selected FacialSlice for a given region, or None."""
        target_region = FacialRegion.from_value(region)
        return self.__selected_slices.get(target_region)

    def get_selected_slices(self):
        """Return a shallow copy of the region -> FacialSlice mapping."""
        return dict(self.__selected_slices)

    def is_complete(self):
        """Return True if all 5 facial regions have a selected slice."""
        return len(self.__selected_slices) == len(FacialRegion.ordered_regions())

    def missing_regions(self):
        """Return ordered list of FacialRegion items still missing a slice."""
        return [
            r for r in FacialRegion.ordered_regions() if r not in self.__selected_slices
        ]

    def __repr__(self):
        return "FaceComposite(composite_id='{0}', slices={1}/5)".format(
            self.__composite_id, len(self.__selected_slices)
        )


class MatchResult:
    """
    Encapsulates the similarity evaluation between a FaceComposite and a single
    CriminalRecord, including per-region breakdown scores and confidence tier.
    """

    def __init__(
        self,
        criminal_id,
        suspect_name,
        overall_score,
        region_scores,
        matcher_name,
        crime_category="",
        risk_level="MEDIUM",
    ):
        if not isinstance(criminal_id, str) or not criminal_id.strip():
            raise ValidationError("MatchResult criminal_id must be non-empty.")
        if not isinstance(suspect_name, str) or not suspect_name.strip():
            raise ValidationError("MatchResult suspect_name must be non-empty.")

        score_val = self._validate_percentage(overall_score, "overall_score")

        validated_regions = {}
        if not isinstance(region_scores, dict) or not region_scores:
            raise ValidationError("region_scores must be a non-empty dictionary.")
        for reg_key, reg_score in region_scores.items():
            reg = FacialRegion.from_value(reg_key)
            validated_regions[reg] = self._validate_percentage(
                reg_score, reg.value
            )

        self.__criminal_id = criminal_id.strip()
        self.__suspect_name = suspect_name.strip()
        self.__overall_score = round(score_val, 2)
        self.__region_scores = validated_regions
        self.__matcher_name = str(matcher_name).strip() or "UnknownMatcher"
        self.__crime_category = str(crime_category).strip()
        self.__risk_level = str(risk_level).strip().upper()
        self.__confidence_tier = MatchConfidenceTier.classify(self.__overall_score)

    @staticmethod
    def _validate_percentage(value, label):
        try:
            num = float(value)
        except (TypeError, ValueError):
            raise ValidationError(
                "Score '{0}' must be a numeric percentage.".format(label)
            )
        if num < 0.0 or num > 100.0:
            raise ValidationError(
                "Score '{0}' must lie between 0.0 and 100.0. Received: {1}".format(
                    label, num
                )
            )
        return num

    @property
    def criminal_id(self):
        return self.__criminal_id

    @property
    def suspect_name(self):
        return self.__suspect_name

    @property
    def overall_score(self):
        return self.__overall_score

    @property
    def region_scores(self):
        return dict(self.__region_scores)

    @property
    def matcher_name(self):
        return self.__matcher_name

    @property
    def crime_category(self):
        return self.__crime_category

    @property
    def risk_level(self):
        return self.__risk_level

    @property
    def confidence_tier(self):
        return self.__confidence_tier

    def to_flat_dict(self):
        """Return a flat dictionary ideal for Pandas DataFrames and CSV export."""
        row = {
            "criminal_id": self.__criminal_id,
            "suspect_name": self.__suspect_name,
            "crime_category": self.__crime_category,
            "risk_level": self.__risk_level,
            "overall_score": self.__overall_score,
            "confidence_tier": self.__confidence_tier.value,
            "matcher": self.__matcher_name,
        }
        for reg in FacialRegion.ordered_regions():
            row[reg.value] = round(self.__region_scores.get(reg, 0.0), 2)
        return row

    def __repr__(self):
        return "MatchResult(criminal_id='{0}', score={1:.2f}%, tier='{2}')".format(
            self.__criminal_id,
            self.__overall_score,
            self.__confidence_tier.value,
        )
