"""
End-to-end integration tests for DatabaseManager, IdentificationEngine,
RBAC authorization, cascade deletes, and audit logging.
"""

import os
import pytest

from cfis.exceptions import (
    AuthenticationError,
    AuthorizationError,
    RecordNotFoundError,
)
from cfis.models.enums import CaseStatus, RiskLevel
from cfis.models.user import Operator
from cfis.processing.synthetic_faces import SyntheticPortraitGenerator
from cfis.services.exporters import CSVReportExporter
from cfis.services.identification_engine import IdentificationEngine


def test_end_to_end_engine_auth_enrollment_matching_and_audit(tmp_path):
    """Exercise full CFIS lifecycle with RBAC enforcement and SQLite persistence."""
    engine = IdentificationEngine(data_dir=str(tmp_path / "cfis_e2e"), auto_seed=True)

    # Authentication checks
    admin = engine.authenticate("admin", "admin123")
    operator = engine.authenticate("operator", "oper123")
    witness = engine.authenticate("witness", "witn123")

    with pytest.raises(AuthenticationError):
        engine.authenticate("admin", "wrong_password")

    # Witness cannot view criminal dossiers or enroll suspects
    with pytest.raises(AuthorizationError):
        engine.get_criminal_records(witness)

    # Operator enrolls a new suspect with a freshly generated portrait
    new_portrait = str(tmp_path / "new_suspect.png")
    SyntheticPortraitGenerator().generate_portrait(
        SyntheticPortraitGenerator.SAMPLE_SUSPECT_PROFILES[0]["visual"],
        new_portrait,
    )
    enrolled = engine.register_criminal_with_portrait(
        acting_user=operator,
        criminal_id="CRM-009",
        full_name="Daniel Ssemakula",
        age=37,
        gender="Male",
        crime_category="Bank Fraud",
        portrait_path=new_portrait,
        risk_level=RiskLevel.HIGH,
        alias="Ledger",
    )
    assert enrolled.has_complete_slices() is True

    # Operator cannot delete records (Administrator only)
    with pytest.raises(AuthorizationError):
        engine.delete_criminal_record(operator, "CRM-009")

    # Witness builds composite and executes matching
    composite, merged_img, matches, df = engine.build_and_match_composite(
        acting_user=witness,
        selected_slices=enrolled.get_all_slices(),
        case_reference="CASE-E2E-009",
        matcher_key="hybrid",
    )
    assert os.path.isfile(composite.merged_image_path)
    assert merged_img.size == (300, 360)
    assert matches[0].criminal_id == "CRM-009"
    assert matches[0].overall_score >= 99.0
    assert len(df) == 9

    # Operator updates case status to IDENTIFIED using match score
    updated = engine.update_case_status(
        acting_user=operator,
        criminal_id="CRM-009",
        new_status=CaseStatus.IDENTIFIED,
        match_confidence=matches[0].overall_score,
    )
    assert updated.case_status == CaseStatus.IDENTIFIED

    # Operator exports CSV report; Witness is denied export
    csv_out = str(tmp_path / "e2e_report.csv")
    saved_csv = engine.export_match_report(
        acting_user=operator,
        exporter=CSVReportExporter(),
        match_results=matches,
        output_path=csv_out,
        case_reference="CASE-E2E-009",
    )
    assert os.path.isfile(saved_csv)

    with pytest.raises(AuthorizationError):
        engine.export_match_report(
            acting_user=witness,
            exporter=CSVReportExporter(),
            match_results=matches,
            output_path=csv_out,
        )

    # Admin creates a new Operator and deletes CRM-009 (cascading slices)
    new_op = Operator("USR-OP-99", "detective_new", "Det. Peter Lule", password="password123")
    engine.create_user(admin, new_op)
    assert len(engine.list_users(admin)) == 4

    engine.delete_criminal_record(admin, "CRM-009")
    with pytest.raises(RecordNotFoundError):
        engine.db.get_criminal_record("CRM-009")

    # Audit trail recorded all actions
    logs = engine.get_audit_logs(admin, limit=50)
    actions = {entry["action"] for entry in logs}
    assert "LOGIN_SUCCESS" in actions
    assert "REGISTER_CRIMINAL" in actions
    assert "RUN_MATCHING" in actions
    assert "EXPORT_REPORT" in actions
    assert "DELETE_CRIMINAL" in actions
