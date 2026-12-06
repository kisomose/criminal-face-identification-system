"""
Object-oriented image processing hierarchy for facial portrait slicing and
interactive composite merging using Pillow and NumPy.

Implements:
- Abstraction: BaseImageProcessor(ABC) hides Pillow/NumPy internals behind
  slice_portrait() and merge_slices().
- Inheritance & Polymorphism: ProportionalFacialSlicer and EnhancedBlendedSlicer
  share normalized image loading and cropping proportions while specializing
  composite seam blending behavior.
"""

from abc import ABC, abstractmethod
import os

import numpy as np
from PIL import Image, ImageEnhance, ImageOps

from cfis.exceptions import ImageProcessingError, ValidationError
from cfis.models.enums import FacialRegion
from cfis.models.facial_slice import FacialSlice


class BaseImageProcessor(ABC):
    """Abstract base class defining the facial slicing and merging interface."""

    STANDARD_WIDTH = 300
    STANDARD_HEIGHT = 360

    # Anatomical horizontal slice proportions: (y_start_ratio, y_end_ratio)
    REGION_BANDS = {
        FacialRegion.HAIR_FOREHEAD: (0.00, 0.25),
        FacialRegion.EYES_EYEBROWS: (0.25, 0.46),
        FacialRegion.NOSE: (0.46, 0.65),
        FacialRegion.LIPS_MOUTH: (0.65, 0.82),
        FacialRegion.JAW_CHIN: (0.82, 1.00),
    }

    def __init__(self, target_width=STANDARD_WIDTH, target_height=STANDARD_HEIGHT):
        if (
            not isinstance(target_width, int)
            or not isinstance(target_height, int)
            or target_width < 100
            or target_height < 120
        ):
            raise ValidationError(
                "Target image dimensions must be integers >= 100x120."
            )
        self._target_width = target_width
        self._target_height = target_height

    @property
    def target_width(self):
        return self._target_width

    @property
    def target_height(self):
        return self._target_height

    def _load_standardized_portrait(self, portrait_path):
        """Load an image file, convert to RGB, and fit to standard portrait size."""
        if not portrait_path or not os.path.isfile(portrait_path):
            raise ImageProcessingError(
                "Portrait image file not found: {0}".format(portrait_path)
            )
        try:
            with Image.open(portrait_path) as img:
                rgb_img = img.convert("RGB")
                fitted = ImageOps.fit(
                    rgb_img,
                    (self._target_width, self._target_height),
                    method=Image.Resampling.LANCZOS,
                )
                return fitted
        except Exception as exc:
            raise ImageProcessingError(
                "Failed to load portrait '{0}': {1}".format(portrait_path, exc)
            )

    @abstractmethod
    def get_processor_name(self):
        """Return a descriptive name for this image processor strategy."""

    @abstractmethod
    def slice_portrait(self, portrait_path, criminal_id, output_dir, feature_hints=None):
        """
        Segment a suspect portrait into 5 FacialSlice objects and save image strips.

        Args:
            portrait_path (str): Path to source suspect portrait image.
            criminal_id (str): Criminal record ID owning the slices.
            output_dir (str): Directory to store cropped PNG strips.
            feature_hints (dict, optional): Region -> anonymized label mapping.

        Returns:
            list[FacialSlice]: Ordered list of 5 FacialSlice objects.
        """

    @abstractmethod
    def merge_slices(self, selected_slices, output_path=None):
        """
        Merge selected FacialSlice objects into a reconstructed PIL Image.

        Args:
            selected_slices (dict): Mapping of FacialRegion -> FacialSlice.
            output_path (str, optional): If provided, save merged image to disk.

        Returns:
            PIL.Image.Image: The reconstructed composite portrait.
        """


class ProportionalFacialSlicer(BaseImageProcessor):
    """
    Standard anatomical slicer that crops standardized portraits along fixed
    facial proportion bands and stacks slices vertically during reconstruction.
    """

    def get_processor_name(self):
        return "Proportional Facial Slicer"

    def slice_portrait(self, portrait_path, criminal_id, output_dir, feature_hints=None):
        """Crop the standardized portrait into 5 horizontal anatomical slices."""
        if not criminal_id or not isinstance(criminal_id, str):
            raise ValidationError("criminal_id must be a non-empty string.")

        portrait = self._load_standardized_portrait(portrait_path)
        os.makedirs(output_dir, exist_ok=True)
        hints = feature_hints if isinstance(feature_hints, dict) else {}

        slices = []
        for idx, region in enumerate(FacialRegion.ordered_regions(), start=1):
            y_start_ratio, y_end_ratio = self.REGION_BANDS[region]
            y_start = int(round(y_start_ratio * self._target_height))
            y_end = int(round(y_end_ratio * self._target_height))

            cropped = portrait.crop((0, y_start, self._target_width, y_end))
            slice_id = "{0}_{1}".format(criminal_id, region.value)
            filename = "{0}.png".format(slice_id)
            slice_path = os.path.join(output_dir, filename)
            cropped.save(slice_path, format="PNG")

            label = hints.get(
                region,
                "{0} Style {1}".format(region.display_label(), idx),
            )
            facial_slice = FacialSlice(
                slice_id=slice_id,
                criminal_id=criminal_id,
                region=region,
                image_path=slice_path,
                width=cropped.width,
                height=cropped.height,
                y_start_ratio=y_start_ratio,
                y_end_ratio=y_end_ratio,
                feature_label=label,
            )
            slices.append(facial_slice)

        return slices

    def _load_slice_strip(self, facial_slice, expected_height):
        """Load and resize a single slice strip to match target band dimensions."""
        if not os.path.isfile(facial_slice.image_path):
            raise ImageProcessingError(
                "Slice image file missing: {0}".format(facial_slice.image_path)
            )
        try:
            with Image.open(facial_slice.image_path) as img:
                rgb_img = img.convert("RGB")
                return rgb_img.resize(
                    (self._target_width, expected_height),
                    resample=Image.Resampling.LANCZOS,
                )
        except Exception as exc:
            raise ImageProcessingError(
                "Failed to load slice '{0}': {1}".format(facial_slice.slice_id, exc)
            )

    def merge_slices(self, selected_slices, output_path=None):
        """Stack selected facial slices directly into a complete composite image."""
        if not isinstance(selected_slices, dict) or not selected_slices:
            raise ValidationError("selected_slices must be a non-empty dictionary.")

        canvas = Image.new("RGB", (self._target_width, self._target_height), (226, 232, 240))
        for region in FacialRegion.ordered_regions():
            y_start_ratio, y_end_ratio = self.REGION_BANDS[region]
            y_start = int(round(y_start_ratio * self._target_height))
            y_end = int(round(y_end_ratio * self._target_height))
            band_height = y_end - y_start

            facial_slice = selected_slices.get(region)
            if facial_slice is not None:
                strip = self._load_slice_strip(facial_slice, band_height)
                canvas.paste(strip, (0, y_start))

        if output_path:
            parent_dir = os.path.dirname(output_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            canvas.save(output_path, format="PNG")

        return canvas


class EnhancedBlendedSlicer(ProportionalFacialSlicer):
    """
    Specialized image processor extending ProportionalFacialSlicer with
    NumPy-based seam feathering and tonal harmonization across facial bands.
    """

    def __init__(
        self,
        target_width=BaseImageProcessor.STANDARD_WIDTH,
        target_height=BaseImageProcessor.STANDARD_HEIGHT,
        feather_pixels=6,
        contrast_factor=1.04,
    ):
        super().__init__(target_width=target_width, target_height=target_height)
        if not isinstance(feather_pixels, int) or feather_pixels < 0 or feather_pixels > 20:
            raise ValidationError("feather_pixels must be an integer between 0 and 20.")
        self._feather_pixels = feather_pixels
        self._contrast_factor = float(contrast_factor)

    @property
    def feather_pixels(self):
        return self._feather_pixels

    def get_processor_name(self):
        return "Enhanced Seam-Blended Slicer"

    def merge_slices(self, selected_slices, output_path=None):
        """
        Merge facial slices and smoothly feather horizontal seam transitions
        using NumPy linear interpolation so composites look cohesive.
        """
        base_composite = super().merge_slices(selected_slices, output_path=None)
        arr = np.asarray(base_composite, dtype=np.float32).copy()

        # Blend across each internal horizontal boundary between facial bands
        if self._feather_pixels > 0:
            ordered = FacialRegion.ordered_regions()
            for idx in range(len(ordered) - 1):
                _, boundary_ratio = self.REGION_BANDS[ordered[idx]]
                seam_y = int(round(boundary_ratio * self._target_height))
                half = self._feather_pixels
                y_top = max(0, seam_y - half)
                y_bot = min(self._target_height - 1, seam_y + half)

                if y_bot > y_top + 1:
                    top_ref = arr[y_top, :, :].copy()
                    bot_ref = arr[y_bot, :, :].copy()
                    span = y_bot - y_top
                    for offset in range(1, span):
                        alpha = float(offset) / float(span)
                        blended = (1.0 - alpha) * top_ref + alpha * bot_ref
                        # Mix 55% original detail with 45% smooth seam transition
                        arr[y_top + offset, :, :] = (
                            0.55 * arr[y_top + offset, :, :] + 0.45 * blended
                        )

        merged_img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        if self._contrast_factor != 1.0:
            merged_img = ImageEnhance.Contrast(merged_img).enhance(self._contrast_factor)

        if output_path:
            parent_dir = os.path.dirname(output_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            merged_img.save(output_path, format="PNG")

        return merged_img
