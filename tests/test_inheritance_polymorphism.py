"""
Unit tests for OOP Milestone 3 (Inheritance & Reusability) and Milestone 4
(Polymorphism & Extensibility).
"""

import os

import pytest

from cfis.exceptions import AuthorizationError
from cfis.matching.matcher import (
    BaseMatcher,
    HybridCompositeMatcher,
    PixelHistogramMatcher,
    SliceFeatureMatcher,
)
from cfis.models.composite import FaceComposite, MatchResult
from cfis.models.enums import ActionPermission, FacialRegion
from cfis.models.user import Administrator, Operator, User, Witness
from cfis.services.exporters import (
    BaseReportExporter,
    CSVReportExporter,
    JSONReportExporter,
    TextSummaryExporter,
)


def test_polymorphic_user_hierarchy_dispatch():
    """Verify uniform polymorphic calls across Administrator, Operator, and Witness."""
    users = [
        Administrator("USR-1", "adm1", "Alice Admin", password="password123"),
        Operator("USR-2", "opr1", "Bob Operator", password="password123"),
        Witness("USR-3", "wit1", "Carol Witness", password="password123"),
    ]

    roles = [u.get_role() for u in users]
    assert roles == ["Administrator", "Operator", "Witness"]

    for u in users:
        assert isinstance(u, User)
        assert len(u.describe_role()) > 20
        assert u.can_perform(ActionPermission.ASSEMBLE_COMPOSITE) is True

    # Role-specific authorization boundaries
    assert users[0].can_perform(ActionPermission.MANAGE_USERS) is True
    assert users[1].can_perform(ActionPermission.MANAGE_USERS) is False
    assert users[1].can_perform(ActionPermission.REGISTER_CRIMINAL) is True
    assert users[2].can_perform(ActionPermission.VIEW_CRIMINAL_RECORDS) is False

    with pytest.raises(AuthorizationError):
        users[2].require_permission(ActionPermission.DELETE_CRIMINAL)


def test_polymorphic_exporters_and_extensibility(tmp_path):
    """Verify all BaseReportExporter subclasses export uniformly and extend cleanly."""
    sample_results = [
        MatchResult(
            criminal_id="CRM-001",
            suspect_name="Marcus Okello",
            overall_score=99.4,
            region_scores={
                FacialRegion.HAIR_FOREHEAD: 99.5,
                FacialRegion.EYES_EYEBROWS: 99.6,
                FacialRegion.NOSE: 99.4,
                FacialRegion.LIPS_MOUTH: 99.3,
                FacialRegion.JAW_CHIN: 99.2,
            },
            matcher_name="HybridCompositeMatcher",
            crime_category="Armed Robbery",
            risk_level="CRITICAL",
        )
    ]

    # Demonstrate Open/Closed Principle by adding a new subclass dynamically
    class MarkdownReportExporter(BaseReportExporter):
        def get_format_name(self):
            return "MARKDOWN"

        def get_file_extension(self):
            return ".md"

        def export(self, match_results, output_path, case_reference="CASE-GENERAL"):
            path = self._ensure_output_dir(output_path)
            lines = ["# Match Report ({0})".format(case_reference)]
            for r in match_results:
                lines.append("- {0}: {1:.2f}%".format(r.suspect_name, r.overall_score))
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(lines))
            return os.path.abspath(path)

    exporters = [
        CSVReportExporter(),
        JSONReportExporter(),
        TextSummaryExporter(),
        MarkdownReportExporter(),
    ]

    for exp in exporters:
        out_file = str(tmp_path / ("report" + exp.get_file_extension()))
        saved_path = exp.export(sample_results, out_file, case_reference="CASE-TEST")
        assert os.path.isfile(saved_path)
        assert os.path.getsize(saved_path) > 0


def test_polymorphic_matcher_extensibility():
    """Verify new BaseMatcher subclasses integrate seamlessly without modifying base logic."""

    class ConstantBaselineMatcher(BaseMatcher):
        def get_algorithm_name(self):
            return "ConstantBaselineMatcher"

        def score_region_slice(self, composite_slice, record_slice):
            return 80.0 if composite_slice.slice_id == record_slice.slice_id else 25.0

    matchers = [
        SliceFeatureMatcher(),
        PixelHistogramMatcher(),
        HybridCompositeMatcher(),
        ConstantBaselineMatcher(),
    ]
    for m in matchers:
        assert isinstance(m, BaseMatcher)
        assert abs(sum(m.region_weights.values()) - 1.0) < 1e-4
        assert len(m.get_algorithm_name()) > 5
