"""
IdentificationEngine: Central application service orchestrating authentication,
suspect enrollment, facial slicing, interactive composite reconstruction,
polymorphic similarity matching, and report export.

Demonstrates Composition over Inheritance: rather than inheriting from a
database class or matcher class, IdentificationEngine composes a
DatabaseManager, a BaseImageProcessor, and a BaseMatcher injected at runtime.
"""

from datetime import datetime
import os
import uuid

from cfis.database.db_manager import DatabaseManager
from cfis.exceptions import (
    AuthenticationError,
    AuthorizationError,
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
from cfis.models.enums import ActionPermission, CaseStatus, FacialRegion, RiskLevel
from cfis.models.user import Administrator, Operator, User, Witness
from cfis.processing.image_processor import (
    BaseImageProcessor,
    EnhancedBlendedSlicer,
    LandmarkAlignedSlicer,
    ProportionalFacialSlicer,
)
from cfis.processing.synthetic_faces import SyntheticPortraitGenerator
from cfis.services.exporters import BaseReportExporter


class IdentificationEngine:
    """High-level facade coordinating all CFIS workflows with RBAC and auditing."""

    def __init__(
        self,
        data_dir,
        db_manager=None,
        image_processor=None,
        matcher=None,
        auto_seed=True,
    ):
        self._data_dir = os.path.abspath(data_dir)
        self._portraits_dir = os.path.join(self._data_dir, "portraits")
        self._slices_dir = os.path.join(self._data_dir, "slices")
        self._composites_dir = os.path.join(self._data_dir, "composites")
        self._exports_dir = os.path.join(self._data_dir, "exports")

        for folder in (
            self._data_dir,
            self._portraits_dir,
            self._slices_dir,
            self._composites_dir,
            self._exports_dir,
        ):
            os.makedirs(folder, exist_ok=True)

        db_path = os.path.join(self._data_dir, "cfis_database.sqlite3")
        self._db = db_manager if db_manager is not None else DatabaseManager(db_path)
        self._processor = (
            image_processor
            if image_processor is not None
            else EnhancedBlendedSlicer()
        )
        self._matcher = (
            matcher if matcher is not None else HybridCompositeMatcher()
        )

        # Available polymorphic strategies registry
        self._matcher_registry = {
            "hybrid": HybridCompositeMatcher(),
            "slice_feature": SliceFeatureMatcher(),
            "pixel_histogram": PixelHistogramMatcher(),
        }
        self._processor_registry = {
            "landmark_aligned": LandmarkAlignedSlicer(),
            "enhanced": EnhancedBlendedSlicer(),
            "proportional": ProportionalFacialSlicer(),
        }

        if auto_seed:
            self.seed_default_data()

        # Automatically align active processor if DB holds real CelebA slices
        if image_processor is None:
            hair_slices = self._db.list_slices_by_region(FacialRegion.HAIR_FOREHEAD)
            if hair_slices and abs(hair_slices[0].y_end_ratio - 0.34) < 0.02:
                self._processor = self._processor_registry["landmark_aligned"]

    @property
    def data_dir(self):
        return self._data_dir

    @property
    def exports_dir(self):
        return self._exports_dir

    @property
    def db(self):
        return self._db

    @property
    def image_processor(self):
        return self._processor

    @property
    def matcher(self):
        return self._matcher

    def set_matcher(self, matcher_or_key):
        """Dynamically switch matching strategy (runtime polymorphism)."""
        if isinstance(matcher_or_key, BaseMatcher):
            self._matcher = matcher_or_key
            return
        key = str(matcher_or_key).strip().lower()
        if key not in self._matcher_registry:
            raise ValidationError(
                "Unknown matcher strategy '{0}'. Available: {1}".format(
                    key, sorted(self._matcher_registry.keys())
                )
            )
        self._matcher = self._matcher_registry[key]

    def set_image_processor(self, processor_or_key):
        """Dynamically switch image slicing/merging strategy."""
        if isinstance(processor_or_key, BaseImageProcessor):
            self._processor = processor_or_key
            return
        key = str(processor_or_key).strip().lower()
        if key not in self._processor_registry:
            raise ValidationError(
                "Unknown image processor '{0}'. Available: {1}".format(
                    key, sorted(self._processor_registry.keys())
                )
            )
        self._processor = self._processor_registry[key]

    # ---- Seeding Demo Users & Synthetic Suspects ----

    def seed_default_data(self):
        """Populate default role accounts and 8 synthetic suspects if DB is empty."""
        if not self._db.list_users():
            default_users = [
                Administrator(
                    user_id="USR-ADM-01",
                    username="admin",
                    full_name="Kisomose Tonny (Chief Admin)",
                    password="admin123",
                    clearance_level=5,
                    department="Forensic Systems Directorate",
                ),
                Operator(
                    user_id="USR-OP-01",
                    username="operator",
                    full_name="Det. Grace Nabirye",
                    password="oper123",
                    badge_number="UG-CID-408",
                    station="Kampala Metro Forensics",
                ),
                Witness(
                    user_id="USR-WIT-01",
                    username="witness",
                    full_name="Eyewitness Session #A14",
                    password="witn123",
                    case_reference="CASE-2026-014",
                    is_anonymized=True,
                ),
            ]
            for user_obj in default_users:
                self._db.save_user(user_obj)
            self._db.log_audit(
                "SYSTEM", "System", "SEED_USERS", "Created default RBAC demo accounts."
            )

        if not self._db.list_criminal_records():
            generator = SyntheticPortraitGenerator()
            for profile in SyntheticPortraitGenerator.SAMPLE_SUSPECT_PROFILES:
                cid = profile["criminal_id"]
                portrait_file = os.path.join(
                    self._portraits_dir, "{0}.png".format(cid)
                )
                generator.generate_portrait(profile["visual"], portrait_file)

                record = CriminalRecord(
                    criminal_id=cid,
                    full_name=profile["full_name"],
                    alias=profile["alias"],
                    age=profile["age"],
                    gender=profile["gender"],
                    crime_category=profile["crime_category"],
                    risk_level=profile["risk_level"],
                    case_status=CaseStatus.UNDER_INVESTIGATION,
                    portrait_path=portrait_file,
                    notes=profile["notes"],
                )
                slices = self._processor.slice_portrait(
                    portrait_path=portrait_file,
                    criminal_id=cid,
                    output_dir=self._slices_dir,
                    feature_hints=profile["hints"],
                )
                for slc in slices:
                    record.add_slice(slc)
                self._db.save_criminal_record(record)

            self._db.log_audit(
                "SYSTEM",
                "System",
                "SEED_SUSPECTS",
                "Generated and sliced 8 sample suspect portraits (40 facial slices).",
            )

    # ---- Authentication & User Management ----

    def authenticate(self, username, password):
        """Authenticate credentials and return the hydrated User subclass."""
        user = self._db.get_user_by_username(username)
        if user is None or not user.verify_password(password):
            self._db.log_audit(
                str(username), "Unknown", "LOGIN_FAILED", "Invalid login credentials."
            )
            raise AuthenticationError("Invalid username or password.")
        if not user.is_active:
            raise AuthenticationError(
                "User account '{0}' is currently deactivated.".format(user.username)
            )
        self._db.log_audit(
            user.username,
            user.get_role(),
            "LOGIN_SUCCESS",
            "Authenticated into CFIS.",
        )
        return user

    def create_user(self, acting_user, new_user):
        """Register a new User account (Administrator permission required)."""
        acting_user.require_permission(ActionPermission.MANAGE_USERS)
        self._db.save_user(new_user)
        self._db.log_audit(
            acting_user.username,
            acting_user.get_role(),
            "CREATE_USER",
            "Created {0} account '{1}' ({2}).".format(
                new_user.get_role(), new_user.username, new_user.user_id
            ),
        )
        return new_user

    def list_users(self, acting_user):
        """Return all users (Administrator permission required)."""
        acting_user.require_permission(ActionPermission.MANAGE_USERS)
        return self._db.list_users()

    # ---- Criminal Enrollment & Facial Slicing ----

    def register_criminal_with_portrait(
        self,
        acting_user,
        criminal_id,
        full_name,
        age,
        gender,
        crime_category,
        portrait_path,
        risk_level=RiskLevel.MEDIUM,
        alias="",
        notes="",
        feature_hints=None,
    ):
        """
        Enroll a new criminal record, automatically slice their portrait into
        5 anatomical facial strips, and persist both record and slices.
        """
        acting_user.require_permission(ActionPermission.REGISTER_CRIMINAL)
        acting_user.require_permission(ActionPermission.SLICE_PORTRAIT)

        record = CriminalRecord(
            criminal_id=criminal_id,
            full_name=full_name,
            age=int(age),
            gender=gender,
            crime_category=crime_category,
            risk_level=risk_level,
            case_status=CaseStatus.UNDER_INVESTIGATION,
            alias=alias,
            portrait_path=portrait_path,
            notes=notes,
        )

        slices = self._processor.slice_portrait(
            portrait_path=portrait_path,
            criminal_id=record.criminal_id,
            output_dir=self._slices_dir,
            feature_hints=feature_hints,
        )
        for slc in slices:
            record.add_slice(slc)

        self._db.save_criminal_record(record)
        self._db.log_audit(
            acting_user.username,
            acting_user.get_role(),
            "REGISTER_CRIMINAL",
            "Enrolled suspect {0} ({1}) and generated {2} facial slices.".format(
                record.criminal_id, record.full_name, len(slices)
            ),
        )
        return record

    def update_case_status(
        self, acting_user, criminal_id, new_status, match_confidence=None
    ):
        """Transition a suspect's case status while enforcing legal state transitions."""
        acting_user.require_permission(ActionPermission.EDIT_CRIMINAL)
        record = self._db.get_criminal_record(criminal_id)
        old_status = record.case_status.value
        record.transition_status(new_status, match_confidence=match_confidence)
        self._db.save_criminal_record(record)
        self._db.log_audit(
            acting_user.username,
            acting_user.get_role(),
            "UPDATE_CASE_STATUS",
            "Case {0} transitioned {1} -> {2}.".format(
                record.criminal_id, old_status, record.case_status.value
            ),
        )
        return record

    def delete_criminal_record(self, acting_user, criminal_id):
        """Remove a criminal record and its slices (Administrator only)."""
        acting_user.require_permission(ActionPermission.DELETE_CRIMINAL)
        self._db.delete_criminal_record(criminal_id)
        self._db.log_audit(
            acting_user.username,
            acting_user.get_role(),
            "DELETE_CRIMINAL",
            "Deleted criminal record {0} and associated slices.".format(criminal_id),
        )

    def get_criminal_records(self, acting_user, search_query=""):
        """Return criminal dossiers for authorized roles."""
        acting_user.require_permission(ActionPermission.VIEW_CRIMINAL_RECORDS)
        return self._db.list_criminal_records(search_query=search_query)

    def get_slice_catalog(self):
        """
        Return anonymized FacialSlice options grouped by FacialRegion so
        eyewitnesses can reconstruct faces without seeing suspect dossiers.
        """
        catalog = {}
        for region in FacialRegion.ordered_regions():
            catalog[region] = self._db.list_slices_by_region(region)
        return catalog

    # ---- Interactive Composite Reconstruction & Matching ----

    def build_and_match_composite(
        self,
        acting_user,
        selected_slices,
        case_reference="CASE-2026-ACTIVE",
        matcher_key=None,
    ):
        """
        Merge eyewitness-selected facial slices into a composite portrait,
        execute the active polymorphic matcher against all criminal records,
        and return (composite, merged_pil_image, match_results, matrix_df).
        """
        acting_user.require_permission(ActionPermission.ASSEMBLE_COMPOSITE)
        acting_user.require_permission(ActionPermission.RUN_MATCHING)

        if matcher_key is not None:
            self.set_matcher(matcher_key)

        comp_id = "CMP-{0}-{1}".format(
            datetime.now().strftime("%Y%m%d%H%M%S"),
            uuid.uuid4().hex[:4].upper(),
        )
        output_file = os.path.join(
            self._composites_dir, "{0}.png".format(comp_id)
        )

        composite = FaceComposite(
            composite_id=comp_id,
            created_by_user_id=acting_user.user_id,
            case_reference=case_reference,
            selected_slices=selected_slices,
            merged_image_path=output_file,
        )

        merged_image = self._processor.merge_slices(
            selected_slices=composite.get_selected_slices(),
            output_path=output_file,
        )

        all_records = self._db.list_criminal_records()
        match_results = self._matcher.match(composite, all_records)
        matrix_df = SimilarityMatrixAnalyzer.build_matrix_dataframe(match_results)

        self._db.save_composite_and_matches(composite, match_results)

        top_summary = (
            "{0} ({1:.2f}%)".format(
                match_results[0].criminal_id, match_results[0].overall_score
            )
            if match_results
            else "No candidates"
        )
        self._db.log_audit(
            acting_user.username,
            acting_user.get_role(),
            "RUN_MATCHING",
            "Composite {0} matched via {1}; top hit: {2}.".format(
                comp_id, self._matcher.get_algorithm_name(), top_summary
            ),
        )
        return composite, merged_image, match_results, matrix_df

    def export_match_report(
        self,
        acting_user,
        exporter,
        match_results,
        output_path,
        case_reference="CASE-GENERAL",
    ):
        """Polymorphically export match results using any BaseReportExporter."""
        acting_user.require_permission(ActionPermission.EXPORT_REPORTS)
        if not isinstance(exporter, BaseReportExporter):
            raise ValidationError("Expected a BaseReportExporter subclass.")
        saved = exporter.export(
            match_results=match_results,
            output_path=output_path,
            case_reference=case_reference,
        )
        self._db.log_audit(
            acting_user.username,
            acting_user.get_role(),
            "EXPORT_REPORT",
            "Exported {0} report to {1}.".format(exporter.get_format_name(), saved),
        )
        return saved

    def get_audit_logs(self, acting_user, limit=60):
        """Return recent audit trail rows (Administrator permission required)."""
        acting_user.require_permission(ActionPermission.VIEW_AUDIT_LOGS)
        return self._db.list_audit_logs(limit=limit)
