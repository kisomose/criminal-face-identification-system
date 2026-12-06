"""
Runnable CLI demonstration script explicitly showcasing all 5 OOP Exam
Milestones (Encapsulation, Abstraction, Inheritance & Reusability,
Polymorphism & Extensibility, and Data Integrity & Matching Verification).

Usage:
    python main.py --demo
"""

import os

from cfis.exceptions import (
    AuthorizationError,
    IllegalStateTransitionError,
    ValidationError,
)
from cfis.matching.matcher import (
    BaseMatcher,
    HybridCompositeMatcher,
    PixelHistogramMatcher,
    SimilarityMatrixAnalyzer,
    SliceFeatureMatcher,
)
from cfis.models.composite import FaceComposite
from cfis.models.criminal_record import CriminalRecord
from cfis.models.enums import ActionPermission, CaseStatus, FacialRegion
from cfis.models.user import Administrator, Operator, Witness
from cfis.services.exporters import (
    CSVReportExporter,
    JSONReportExporter,
    TextSummaryExporter,
)


def print_banner(title):
    line = "=" * 76
    print("\n" + line)
    print(title)
    print(line)


def run_all_milestone_demos(engine):
    """Execute structured demonstrations for OOP Milestones 1 through 5."""
    print_banner("CRIMINAL FACE IDENTIFICATION SYSTEM (CFIS) - OOP MILESTONES DEMO")

    # ------------------------------------------------------------------
    # MILESTONE 1 & 2: ENCAPSULATION, ABSTRACTION & VALIDATION
    # ------------------------------------------------------------------
    print_banner("MILESTONE 2: ENCAPSULATION, ABSTRACTION & INPUT VALIDATION")
    admin = engine.authenticate("admin", "admin123")
    print("Authenticated user : {0}".format(repr(admin)))
    print("Password hashed    : {0}...".format(admin.password_hash[:24]))
    print("Verify good pass   : {0}".format(admin.verify_password("admin123")))
    print("Verify bad pass    : {0}".format(admin.verify_password("wrong")))

    try:
        CriminalRecord(
            criminal_id="CRM-INVALID",
            full_name="",
            age=-10,
            gender="Male",
            crime_category="Theft",
        )
    except ValidationError as exc:
        print("Validation guard   : Blocked invalid CriminalRecord -> {0}".format(exc))

    # ------------------------------------------------------------------
    # MILESTONE 3: INHERITANCE & CODE REUSABILITY
    # ------------------------------------------------------------------
    print_banner("MILESTONE 3: INHERITANCE HIERARCHY & CODE REUSABILITY")
    users = engine.list_users(admin)
    for usr in users:
        print(
            "  [{0:<13}] {1} | Permissions: {2}".format(
                usr.get_role(), usr.full_name, len(usr.get_permissions())
            )
        )
        print("     -> {0}".format(usr.describe_role()))

    print("\nDesign Risk Avoided: Fragile Base Class & Deep Inheritance.")
    print(
        "How Avoided: Shallow 2-level ABC hierarchies paired with Composition over\n"
        "Inheritance inside IdentificationEngine (injects DatabaseManager,\n"
        "BaseImageProcessor, and BaseMatcher independently)."
    )

    # ------------------------------------------------------------------
    # MILESTONE 4: POLYMORPHISM & FLEXIBLE BEHAVIOR
    # ------------------------------------------------------------------
    print_banner("MILESTONE 4: POLYMORPHISM & EXTENSIBILITY")
    records = engine.get_criminal_records(admin)
    target_suspect = records[0]
    exact_composite = FaceComposite(
        composite_id="CMP-DEMO-001",
        created_by_user_id=admin.user_id,
        case_reference="CASE-DEMO-2026",
        selected_slices=target_suspect.get_all_slices(),
    )

    # Demonstrate uniform polymorphic dispatch across all BaseMatcher subclasses
    # plus a dynamically extended custom matcher!
    class WeightedEyesBoostMatcher(BaseMatcher):
        """Example extension showing Open/Closed Principle extensibility."""

        def get_algorithm_name(self):
            return "WeightedEyesBoostMatcher (Custom Extension)"

        def score_region_slice(self, composite_slice, record_slice):
            return 99.5 if composite_slice.slice_id == record_slice.slice_id else 42.0

    matchers = [
        SliceFeatureMatcher(),
        PixelHistogramMatcher(),
        HybridCompositeMatcher(),
        WeightedEyesBoostMatcher(),
    ]

    print(
        "Target reconstructed suspect: {0} ({1})".format(
            target_suspect.full_name, target_suspect.criminal_id
        )
    )
    for matcher in matchers:
        ranked = matcher.match(exact_composite, records)
        top = ranked[0]
        runner_up = ranked[1]
        print(
            "  Matcher: {0:<52} -> #1 {1} ({2:.2f}%) | #2 {3} ({4:.2f}%)".format(
                matcher.get_algorithm_name(),
                top.criminal_id,
                top.overall_score,
                runner_up.criminal_id,
                runner_up.overall_score,
            )
        )

    # Polymorphic report exporters
    hybrid_ranked = HybridCompositeMatcher().match(exact_composite, records)
    print("\nPolymorphic Report Exporters:")
    for exporter in (CSVReportExporter(), JSONReportExporter(), TextSummaryExporter()):
        out_path = os.path.join(
            engine.exports_dir,
            "demo_report{0}".format(exporter.get_file_extension()),
        )
        saved = engine.export_match_report(
            admin, exporter, hybrid_ranked, out_path, case_reference="CASE-DEMO-2026"
        )
        print("  Exported {0:<4} -> {1}".format(exporter.get_format_name(), saved))

    # ------------------------------------------------------------------
    # MILESTONE 5: DATA INTEGRITY, STATE TRANSITIONS & SIMILARITY MATRIX
    # ------------------------------------------------------------------
    print_banner("MILESTONE 5: DATA INTEGRITY & PANDAS SIMILARITY MATRIX")
    witness = engine.authenticate("witness", "witn123")
    try:
        engine.delete_criminal_record(witness, "CRM-001")
    except AuthorizationError as exc:
        print("RBAC Integrity     : {0}".format(exc))

    sample_case = CriminalRecord(
        criminal_id="CRM-STATE-DEMO",
        full_name="State Guard Demo",
        age=29,
        gender="Male",
        crime_category="Burglary",
        case_status=CaseStatus.OPEN,
    )
    try:
        sample_case.transition_status(CaseStatus.ARCHIVED)
    except IllegalStateTransitionError as exc:
        print("State Integrity    : {0}".format(exc))

    df = SimilarityMatrixAnalyzer.build_matrix_dataframe(hybrid_ranked)
    cols = [
        "criminal_id",
        "suspect_name",
        "overall_score",
        "confidence_tier",
        "eyes_eyebrows",
        "nose",
        "lips_mouth",
    ]
    print("\nTop Suspects Similarity Matrix (Pandas DataFrame):")
    print(df[cols].to_string())
    print("\nDemo completed successfully with zero errors.")
