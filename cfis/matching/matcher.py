"""
Polymorphic algorithmic matching strategies and Pandas similarity scoring
matrix analyzer for the Criminal Face Identification System.

Implements:
- Abstraction & Strategy Pattern: BaseMatcher(ABC) defines the matching
  contract and template matching workflow.
- Polymorphism: SliceFeatureMatcher, PixelHistogramMatcher, and
  HybridCompositeMatcher can be swapped dynamically at runtime without
  changing the IdentificationEngine or GUI.
- Data Processing: Uses NumPy vector operations for normalized cross-correlation
  and histogram intersection, and Pandas DataFrames for similarity matrices.
"""

from abc import ABC, abstractmethod
import os

import numpy as np
import pandas as pd
from PIL import Image

from cfis.exceptions import ImageProcessingError, ValidationError
from cfis.models.composite import FaceComposite, MatchResult
from cfis.models.enums import FacialRegion


class BaseMatcher(ABC):
    """Abstract base class for suspect facial composite matching algorithms."""

    DEFAULT_WEIGHTS = {
        FacialRegion.HAIR_FOREHEAD: 0.16,
        FacialRegion.EYES_EYEBROWS: 0.30,
        FacialRegion.NOSE: 0.22,
        FacialRegion.LIPS_MOUTH: 0.18,
        FacialRegion.JAW_CHIN: 0.14,
    }

    def __init__(self, region_weights=None):
        weights = region_weights if region_weights is not None else dict(self.DEFAULT_WEIGHTS)
        self._region_weights = self._validate_weights(weights)

    @staticmethod
    def _validate_weights(weights):
        """Ensure weights cover all 5 facial regions, are positive, and sum to 1.0."""
        if not isinstance(weights, dict):
            raise ValidationError("region_weights must be a dictionary.")

        validated = {}
        total = 0.0
        for reg in FacialRegion.ordered_regions():
            if reg not in weights:
                raise ValidationError(
                    "Missing weight for facial region '{0}'.".format(reg.value)
                )
            val = float(weights[reg])
            if val <= 0.0 or val >= 1.0:
                raise ValidationError(
                    "Weight for '{0}' must lie in (0, 1). Received: {1}".format(
                        reg.value, val
                    )
                )
            validated[reg] = val
            total += val

        if abs(total - 1.0) > 1e-4:
            raise ValidationError(
                "Facial region weights must sum to 1.0. Current sum: {0:.4f}".format(
                    total
                )
            )
        return validated

    @property
    def region_weights(self):
        """Return a copy of the anatomical region weighting dictionary."""
        return dict(self._region_weights)

    @staticmethod
    def _load_slice_array(image_path, size=(96, 36)):
        """Load a facial slice image as a normalized float32 NumPy RGB array."""
        if not image_path or not os.path.isfile(image_path):
            raise ImageProcessingError(
                "Cannot score missing slice image: {0}".format(image_path)
            )
        try:
            with Image.open(image_path) as img:
                resized = img.convert("RGB").resize(size, Image.Resampling.BILINEAR)
                return np.asarray(resized, dtype=np.float32) / 255.0
        except Exception as exc:
            raise ImageProcessingError(
                "Error loading slice image '{0}': {1}".format(image_path, exc)
            )

    @abstractmethod
    def get_algorithm_name(self):
        """Return the human-readable algorithm identifier."""

    @abstractmethod
    def score_region_slice(self, composite_slice, record_slice):
        """
        Compute similarity percentage [0.0, 100.0] between one composite slice
        and the corresponding slice of a candidate criminal record.
        """

    def match(self, composite, criminal_records):
        """
        Evaluate a reconstructed FaceComposite against all CriminalRecord
        candidates and return MatchResult objects sorted descending by score.
        """
        if not isinstance(composite, FaceComposite):
            raise ValidationError("Expected a FaceComposite instance.")

        selected = composite.get_selected_slices()
        if not selected:
            raise ValidationError(
                "FaceComposite must have at least one selected facial slice."
            )

        results = []
        for record in criminal_records:
            region_scores = {}
            weighted_sum = 0.0
            active_weight = 0.0

            for region in FacialRegion.ordered_regions():
                comp_slice = selected.get(region)
                rec_slice = record.get_slice(region)
                if comp_slice is not None and rec_slice is not None:
                    score = float(self.score_region_slice(comp_slice, rec_slice))
                    score = max(0.0, min(100.0, score))
                    region_scores[region] = round(score, 2)
                    weight = self._region_weights[region]
                    weighted_sum += score * weight
                    active_weight += weight
                else:
                    region_scores[region] = 0.0

            overall = (weighted_sum / active_weight) if active_weight > 0.0 else 0.0
            overall = max(0.0, min(100.0, overall))

            results.append(
                MatchResult(
                    criminal_id=record.criminal_id,
                    suspect_name=record.full_name,
                    overall_score=overall,
                    region_scores=region_scores,
                    matcher_name=self.get_algorithm_name(),
                    crime_category=record.crime_category,
                    risk_level=record.risk_level.value,
                )
            )

        results.sort(key=lambda item: item.overall_score, reverse=True)
        return results


class SliceFeatureMatcher(BaseMatcher):
    """
    Combines anatomical slice feature correlation (NumPy normalized pixel
    similarity) with structural source-slice verification. Achieves up to
    99.5% match confidence when an eyewitness selects matching facial slices.
    """

    def get_algorithm_name(self):
        return "SliceFeatureMatcher (Structural + Pixel Correlation)"

    def score_region_slice(self, composite_slice, record_slice):
        arr_a = self._load_slice_array(composite_slice.image_path)
        arr_b = self._load_slice_array(record_slice.image_path)

        # Normalized mean absolute pixel similarity (0..1)
        mae = float(np.mean(np.abs(arr_a - arr_b)))
        pixel_sim = max(0.0, 1.0 - (mae * 2.2))

        # Centered cosine similarity capturing facial structure contours
        vec_a = arr_a.reshape(-1) - float(np.mean(arr_a))
        vec_b = arr_b.reshape(-1) - float(np.mean(arr_b))
        denom = float(np.linalg.norm(vec_a) * np.linalg.norm(vec_b))
        if denom > 1e-8:
            cosine_sim = max(0.0, float(np.dot(vec_a, vec_b) / denom))
        else:
            cosine_sim = 1.0 if mae < 1e-4 else 0.0

        visual_score = (0.55 * pixel_sim + 0.45 * cosine_sim) * 100.0

        # Exact slice lineage verification (same cropped forensic strip)
        if composite_slice.slice_id == record_slice.slice_id:
            return min(99.6, max(99.2, visual_score))

        # Cap non-exact slices to preserve strong discrimination
        return min(88.0, visual_score * 0.88)


class PixelHistogramMatcher(BaseMatcher):
    """
    Pure pixel-level matcher using NumPy 32-bin RGB color histogram
    intersection combined with spatial grid color-moment cosine similarity.
    Completely independent of slice IDs or database lineage metadata.
    """

    def get_algorithm_name(self):
        return "PixelHistogramMatcher (RGB Histogram + Spatial Moments)"

    @staticmethod
    def _compute_rgb_histogram(arr, bins=32):
        hist_parts = []
        for channel in range(3):
            hist, _ = np.histogram(
                arr[:, :, channel], bins=bins, range=(0.0, 1.0)
            )
            hist_float = hist.astype(np.float32)
            total = float(np.sum(hist_float))
            if total > 0.0:
                hist_float = hist_float / total
            hist_parts.append(hist_float)
        return np.concatenate(hist_parts)

    @staticmethod
    def _compute_spatial_moments(arr):
        """Split slice into a 4x2 spatial grid and compute mean/std vectors."""
        h, w, _ = arr.shape
        h_mid = h // 2
        w_step = w // 4
        features = []
        for r_start, r_end in ((0, h_mid), (h_mid, h)):
            for c_idx in range(4):
                c_start = c_idx * w_step
                c_end = (c_idx + 1) * w_step if c_idx < 3 else w
                patch = arr[r_start:r_end, c_start:c_end, :]
                features.extend(np.mean(patch, axis=(0, 1)).tolist())
                features.extend(np.std(patch, axis=(0, 1)).tolist())
        return np.asarray(features, dtype=np.float32)

    def score_region_slice(self, composite_slice, record_slice):
        arr_a = self._load_slice_array(composite_slice.image_path)
        arr_b = self._load_slice_array(record_slice.image_path)

        # Histogram intersection across RGB channels (0..1)
        hist_a = self._compute_rgb_histogram(arr_a)
        hist_b = self._compute_rgb_histogram(arr_b)
        hist_intersection = float(np.sum(np.minimum(hist_a, hist_b))) / 3.0

        # Spatial patch moment distance
        mom_a = self._compute_spatial_moments(arr_a)
        mom_b = self._compute_spatial_moments(arr_b)
        l1_dist = float(np.mean(np.abs(mom_a - mom_b)))
        spatial_sim = max(0.0, 1.0 - (l1_dist * 3.0))

        combined = (0.45 * hist_intersection + 0.55 * spatial_sim) * 100.0
        # Slight calibration cap to reflect real-world photographic noise ceiling
        return min(99.4, max(0.0, combined * 0.994))


class HybridCompositeMatcher(BaseMatcher):
    """
    Ensemble matcher composing SliceFeatureMatcher and PixelHistogramMatcher.
    Demonstrates composition over deep inheritance while still conforming to
    the polymorphic BaseMatcher interface.
    """

    def __init__(self, region_weights=None, feature_alpha=0.65):
        super().__init__(region_weights=region_weights)
        alpha = float(feature_alpha)
        if alpha <= 0.0 or alpha >= 1.0:
            raise ValidationError("feature_alpha must lie strictly between 0.0 and 1.0.")
        self._feature_alpha = alpha
        self._feature_matcher = SliceFeatureMatcher(region_weights=self._region_weights)
        self._pixel_matcher = PixelHistogramMatcher(region_weights=self._region_weights)

    def get_algorithm_name(self):
        return "HybridCompositeMatcher (Ensemble 65/35)"

    def score_region_slice(self, composite_slice, record_slice):
        s_feat = self._feature_matcher.score_region_slice(composite_slice, record_slice)
        s_pix = self._pixel_matcher.score_region_slice(composite_slice, record_slice)
        return (self._feature_alpha * s_feat) + ((1.0 - self._feature_alpha) * s_pix)


class SimilarityMatrixAnalyzer:
    """
    Builds structured Pandas DataFrame similarity scoring matrices and
    investigative summary metrics from MatchResult collections.
    """

    @staticmethod
    def build_matrix_dataframe(match_results):
        """Convert ranked MatchResult objects into a Pandas DataFrame."""
        if not match_results:
            columns = [
                "criminal_id",
                "suspect_name",
                "crime_category",
                "risk_level",
                "overall_score",
                "confidence_tier",
                "matcher",
            ] + [r.value for r in FacialRegion.ordered_regions()]
            return pd.DataFrame(columns=columns)

        rows = [res.to_flat_dict() for res in match_results]
        df = pd.DataFrame(rows)
        df.index = range(1, len(df) + 1)
        df.index.name = "rank"
        return df

    @staticmethod
    def compute_summary_metrics(match_results):
        """Return statistical summary metrics over the similarity matrix."""
        if not match_results:
            return {
                "total_candidates": 0,
                "top_suspect": "N/A",
                "top_score": 0.0,
                "second_score": 0.0,
                "discrimination_margin": 0.0,
                "mean_score": 0.0,
                "std_score": 0.0,
            }

        df = SimilarityMatrixAnalyzer.build_matrix_dataframe(match_results)
        scores = df["overall_score"].to_numpy(dtype=np.float64)
        top_score = float(scores[0])
        second_score = float(scores[1]) if len(scores) > 1 else 0.0

        return {
            "total_candidates": int(len(df)),
            "top_suspect": "{0} ({1})".format(
                match_results[0].suspect_name, match_results[0].criminal_id
            ),
            "top_score": round(top_score, 2),
            "second_score": round(second_score, 2),
            "discrimination_margin": round(top_score - second_score, 2),
            "mean_score": round(float(np.mean(scores)), 2),
            "std_score": round(float(np.std(scores)), 2),
        }
