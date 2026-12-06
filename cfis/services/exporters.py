"""
Polymorphic report exporter hierarchy for CFIS investigative outputs.

Demonstrates polymorphism and the Open/Closed Principle: new export formats
(e.g., XML, HTML) can be added by subclassing BaseReportExporter without
altering the IdentificationEngine or GUI export pipeline.
"""

from abc import ABC, abstractmethod
import csv
from datetime import datetime
import json
import os

from cfis.exceptions import ValidationError
from cfis.matching.matcher import SimilarityMatrixAnalyzer
from cfis.models.enums import FacialRegion


class BaseReportExporter(ABC):
    """Abstract base class for exporting facial matching reports."""

    @abstractmethod
    def get_format_name(self):
        """Return the export format label (e.g., 'CSV', 'JSON', 'TXT')."""

    @abstractmethod
    def get_file_extension(self):
        """Return the file extension including leading dot."""

    @abstractmethod
    def export(self, match_results, output_path, case_reference="CASE-GENERAL"):
        """Write match results to output_path and return the absolute saved path."""

    @staticmethod
    def _ensure_output_dir(output_path):
        if not isinstance(output_path, str) or not output_path.strip():
            raise ValidationError("output_path must be a non-empty string.")
        parent_dir = os.path.dirname(output_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        return output_path


class CSVReportExporter(BaseReportExporter):
    """Exports the similarity scoring matrix to a clean CSV spreadsheet."""

    def get_format_name(self):
        return "CSV"

    def get_file_extension(self):
        return ".csv"

    def export(self, match_results, output_path, case_reference="CASE-GENERAL"):
        path = self._ensure_output_dir(output_path)
        fieldnames = [
            "rank",
            "case_reference",
            "criminal_id",
            "suspect_name",
            "crime_category",
            "risk_level",
            "overall_score",
            "confidence_tier",
            "matcher",
        ] + [r.value for r in FacialRegion.ordered_regions()]

        with open(path, mode="w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for rank_idx, result in enumerate(match_results, start=1):
                row = result.to_flat_dict()
                row["rank"] = rank_idx
                row["case_reference"] = case_reference
                writer.writerow(row)
        return os.path.abspath(path)


class JSONReportExporter(BaseReportExporter):
    """Exports structured JSON containing metadata, summary metrics, and ranked results."""

    def get_format_name(self):
        return "JSON"

    def get_file_extension(self):
        return ".json"

    def export(self, match_results, output_path, case_reference="CASE-GENERAL"):
        path = self._ensure_output_dir(output_path)
        payload = {
            "system": "Criminal Face Identification System (CFIS)",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "case_reference": case_reference,
            "summary": SimilarityMatrixAnalyzer.compute_summary_metrics(match_results),
            "matches": [res.to_flat_dict() for res in match_results],
        }
        with open(path, mode="w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        return os.path.abspath(path)


class TextSummaryExporter(BaseReportExporter):
    """Exports a formatted plain-text forensic briefing report."""

    def get_format_name(self):
        return "TXT"

    def get_file_extension(self):
        return ".txt"

    def export(self, match_results, output_path, case_reference="CASE-GENERAL"):
        path = self._ensure_output_dir(output_path)
        summary = SimilarityMatrixAnalyzer.compute_summary_metrics(match_results)
        lines = [
            "========================================================================",
            "CRIMINAL FACE IDENTIFICATION SYSTEM (CFIS) - FORENSIC MATCH BRIEFING",
            "========================================================================",
            "Generated At   : {0}".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            "Case Reference : {0}".format(case_reference),
            "Candidates     : {0}".format(summary["total_candidates"]),
            "Top Match      : {0} ({1:.2f}%)".format(
                summary["top_suspect"], summary["top_score"]
            ),
            "Margin vs #2   : +{0:.2f}%".format(summary["discrimination_margin"]),
            "------------------------------------------------------------------------",
            "RANKED SIMILARITY SCORES",
            "------------------------------------------------------------------------",
        ]
        for idx, res in enumerate(match_results, start=1):
            lines.append(
                "#{0} | {1} | {2:<18} | Score: {3:6.2f}% | Tier: {4}".format(
                    idx,
                    res.criminal_id,
                    res.suspect_name,
                    res.overall_score,
                    res.confidence_tier.value,
                )
            )
        lines.append("========================================================================")

        with open(path, mode="w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        return os.path.abspath(path)
