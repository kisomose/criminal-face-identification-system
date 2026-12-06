"""
Unit & integration tests for facial image slicing, composite merging,
and algorithmic matching accuracy (verifying up to 99%+ match capability).
"""

import os

from PIL import Image
import pytest

from cfis.exceptions import ImageProcessingError, ValidationError
from cfis.matching.matcher import (
    HybridCompositeMatcher,
    PixelHistogramMatcher,
    SimilarityMatrixAnalyzer,
    SliceFeatureMatcher,
)
from cfis.models.composite import FaceComposite
from cfis.models.enums import FacialRegion
from cfis.processing.image_processor import (
    EnhancedBlendedSlicer,
    ProportionalFacialSlicer,
)
from cfis.services.identification_engine import IdentificationEngine


def test_slicing_and_merging_both_processors(tmp_path):
    """Verify both ProportionalFacialSlicer and EnhancedBlendedSlicer produce valid images."""
    engine = IdentificationEngine(data_dir=str(tmp_path / "cfis_data"), auto_seed=True)
    records = engine.db.list_criminal_records()
    assert len(records) == 8

    target = records[0]
    assert target.has_complete_slices() is True

    selected = target.get_all_slices()
    for processor in (ProportionalFacialSlicer(), EnhancedBlendedSlicer()):
        out_path = str(tmp_path / ("merged_" + processor.__class__.__name__ + ".png"))
        merged = processor.merge_slices(selected, output_path=out_path)
        assert isinstance(merged, Image.Image)
        assert merged.size == (300, 360)
        assert os.path.isfile(out_path)


def test_exact_composite_achieves_99_percent_match_across_matchers(tmp_path):
    """
    Verify core proposal objective: reconstructing a suspect's 5 slices
    accurately identifies the exact criminal record with >= 99% similarity.
    """
    engine = IdentificationEngine(data_dir=str(tmp_path / "cfis_match"), auto_seed=True)
    records = engine.db.list_criminal_records()
    target = records[2]  # Derrick Kato (CRM-003)

    composite = FaceComposite(
        composite_id="CMP-EXACT-003",
        created_by_user_id="USR-OP-01",
        selected_slices=target.get_all_slices(),
    )

    for matcher in (
        SliceFeatureMatcher(),
        PixelHistogramMatcher(),
        HybridCompositeMatcher(),
    ):
        results = matcher.match(composite, records)
        assert results[0].criminal_id == target.criminal_id
        assert results[0].overall_score >= 99.0
        # Ensure strong separation between #1 true suspect and #2 runner-up
        assert results[0].overall_score - results[1].overall_score > 10.0

    # Verify Pandas similarity matrix structure
    hybrid_results = HybridCompositeMatcher().match(composite, records)
    df = SimilarityMatrixAnalyzer.build_matrix_dataframe(hybrid_results)
    assert len(df) == 8
    assert "overall_score" in df.columns
    for region in FacialRegion.ordered_regions():
        assert region.value in df.columns


def test_partial_mixed_composite_ranks_majority_suspect_first(tmp_path):
    """
    Verify realistic eyewitness memory recall: 4/5 correct slices + 1 mistaken
    slice still ranks the true suspect #1 with high confidence.
    """
    engine = IdentificationEngine(data_dir=str(tmp_path / "cfis_mixed"), auto_seed=True)
    records = engine.db.list_criminal_records()
    true_suspect = records[0]  # Marcus Okello
    distractor = records[1]    # Elena Vance

    mixed_slices = true_suspect.get_all_slices()
    mixed_slices[FacialRegion.JAW_CHIN] = distractor.get_slice(FacialRegion.JAW_CHIN)

    composite = FaceComposite(
        composite_id="CMP-MIXED-001",
        created_by_user_id="USR-WIT-01",
        selected_slices=mixed_slices,
    )
    results = HybridCompositeMatcher().match(composite, records)
    assert results[0].criminal_id == true_suspect.criminal_id
    assert results[0].overall_score > 85.0


def test_invalid_weights_and_missing_image_error_handling():
    """Verify invalid matcher weights and missing portraits raise domain exceptions."""
    with pytest.raises(ValidationError):
        SliceFeatureMatcher(
            region_weights={
                FacialRegion.HAIR_FOREHEAD: 0.5,
                FacialRegion.EYES_EYEBROWS: 0.5,
                FacialRegion.NOSE: 0.5,
                FacialRegion.LIPS_MOUTH: 0.5,
                FacialRegion.JAW_CHIN: 0.5,
            }
        )

    slicer = ProportionalFacialSlicer()
    with pytest.raises(ImageProcessingError):
        slicer.slice_portrait("nonexistent_portrait.png", "CRM-404", ".")
