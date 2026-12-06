"""
FacialSlice domain model representing one cropped anatomical facial feature.
"""

from cfis.exceptions import ValidationError
from cfis.models.enums import FacialRegion


class FacialSlice:
    """
    Encapsulates a segmented facial feature image strip (e.g., eyes, nose, lips)
    derived from a criminal suspect portrait.
    """

    def __init__(
        self,
        slice_id,
        criminal_id,
        region,
        image_path,
        width,
        height,
        y_start_ratio,
        y_end_ratio,
        feature_label="",
    ):
        """
        Initialize and validate a FacialSlice entity.

        Args:
            slice_id (str): Unique identifier for this slice.
            criminal_id (str): Owning criminal record identifier.
            region (FacialRegion or str): Anatomical region represented.
            image_path (str): Path to the cropped slice image file.
            width (int): Pixel width of the slice (> 0).
            height (int): Pixel height of the slice (> 0).
            y_start_ratio (float): Normalized top crop coordinate [0.0, 1.0).
            y_end_ratio (float): Normalized bottom crop coordinate (0.0, 1.0].
            feature_label (str): Anonymized descriptor shown to witnesses.
        """
        self.__slice_id = self._validate_text(slice_id, "slice_id")
        self.__criminal_id = self._validate_text(criminal_id, "criminal_id")
        try:
            self.__region = FacialRegion.from_value(region)
        except ValueError as exc:
            raise ValidationError(str(exc))

        self.__image_path = self._validate_text(image_path, "image_path")
        self.__width = self._validate_positive_int(width, "width")
        self.__height = self._validate_positive_int(height, "height")
        self.__y_start_ratio, self.__y_end_ratio = self._validate_ratios(
            y_start_ratio, y_end_ratio
        )
        self.__feature_label = (
            feature_label.strip()
            if isinstance(feature_label, str) and feature_label.strip()
            else "{0} #{1}".format(self.__region.display_label(), self.__slice_id)
        )

    @staticmethod
    def _validate_text(value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(
                "FacialSlice field '{0}' must be a non-empty string.".format(field_name)
            )
        return value.strip()

    @staticmethod
    def _validate_positive_int(value, field_name):
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValidationError(
                "FacialSlice field '{0}' must be a positive integer.".format(field_name)
            )
        return value

    @staticmethod
    def _validate_ratios(start_ratio, end_ratio):
        try:
            start_val = float(start_ratio)
            end_val = float(end_ratio)
        except (TypeError, ValueError):
            raise ValidationError("Slice crop ratios must be numeric values.")

        if start_val < 0.0 or end_val > 1.0 or start_val >= end_val:
            raise ValidationError(
                "Invalid crop ratios ({0}, {1}): require 0.0 <= start < end <= 1.0.".format(
                    start_val, end_val
                )
            )
        return start_val, end_val

    @property
    def slice_id(self):
        return self.__slice_id

    @property
    def criminal_id(self):
        return self.__criminal_id

    @property
    def region(self):
        return self.__region

    @property
    def image_path(self):
        return self.__image_path

    @property
    def width(self):
        return self.__width

    @property
    def height(self):
        return self.__height

    @property
    def y_start_ratio(self):
        return self.__y_start_ratio

    @property
    def y_end_ratio(self):
        return self.__y_end_ratio

    @property
    def feature_label(self):
        return self.__feature_label

    def to_dict(self):
        """Serialize slice attributes into a dictionary."""
        return {
            "slice_id": self.__slice_id,
            "criminal_id": self.__criminal_id,
            "region": self.__region.value,
            "image_path": self.__image_path,
            "width": self.__width,
            "height": self.__height,
            "y_start_ratio": self.__y_start_ratio,
            "y_end_ratio": self.__y_end_ratio,
            "feature_label": self.__feature_label,
        }

    def __repr__(self):
        return "FacialSlice(slice_id='{0}', criminal_id='{1}', region='{2}')".format(
            self.__slice_id,
            self.__criminal_id,
            self.__region.value,
        )
