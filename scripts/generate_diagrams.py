"""
Generates publication-quality UML, Architecture, ER, and Evaluation figures
as PNG files for inclusion in docs/SYSTEM_DESIGN.md and the CSC8101 Final
Project Report (.docx).
"""

import os
import sys

# Ensure project root is importable when invoked directly
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

from cfis.matching.matcher import (
    HybridCompositeMatcher,
    PixelHistogramMatcher,
    SimilarityMatrixAnalyzer,
    SliceFeatureMatcher,
)
from cfis.models.composite import FaceComposite
from cfis.models.enums import FacialRegion
from cfis.services.identification_engine import IdentificationEngine


def _draw_uml_box(ax, x, y, w, h, title, attrs, methods, header_color="#1E3A8A", stereo=None):
    """Draw a clean 3-compartment UML class box."""
    # Outer box
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.3,
        edgecolor="#0F172A",
        facecolor="#FFFFFF",
    )
    ax.add_patch(box)

    header_h = 0.58 if stereo else 0.42
    hdr = FancyBboxPatch(
        (x, y + h - header_h),
        w,
        header_h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        linewidth=1.1,
        edgecolor="#0F172A",
        facecolor=header_color,
    )
    ax.add_patch(hdr)

    if stereo:
        ax.text(
            x + w / 2.0,
            y + h - 0.17,
            stereo,
            ha="center",
            va="center",
            fontsize=6.5,
            color="#DBEAFE",
            style="italic",
        )
        ax.text(
            x + w / 2.0,
            y + h - 0.40,
            title,
            ha="center",
            va="center",
            fontsize=8.2,
            fontweight="bold",
            color="white",
        )
    else:
        ax.text(
            x + w / 2.0,
            y + h - header_h / 2.0,
            title,
            ha="center",
            va="center",
            fontsize=7.3 if len(title) > 18 else 8.1,
            fontweight="bold",
            color="white",
        )

    body_top = y + h - header_h - 0.08
    mid_y = y + (h - header_h) * 0.48
    ax.plot([x, x + w], [mid_y, mid_y], color="#94A3B8", linewidth=0.9)

    ax.text(
        x + 0.10,
        body_top,
        "\n".join(attrs),
        ha="left",
        va="top",
        fontsize=6.3,
        color="#1E293B",
        family="monospace",
        linespacing=1.22,
    )
    ax.text(
        x + 0.10,
        mid_y - 0.07,
        "\n".join(methods),
        ha="left",
        va="top",
        fontsize=6.3,
        color="#0F172A",
        family="monospace",
        linespacing=1.22,
    )


def generate_uml_class_diagram(output_path):
    """Render the complete UML Class Diagram with multiplicities and relationships."""
    fig, ax = plt.subplots(figsize=(15.5, 10.5), dpi=180)
    ax.set_xlim(0, 15.5)
    ax.set_ylim(0, 10.5)
    ax.axis("off")

    ax.text(
        7.75,
        10.22,
        "Criminal Face Identification System (CFIS) - UML Class Diagram",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#0F172A",
    )

    # Row 1: User Hierarchy (left) & IdentificationEngine (center) & BaseMatcher (right)
    _draw_uml_box(
        ax, 0.3, 7.6, 3.6, 2.25, "User",
        ["- __user_id: str", "- __username: str", "- __full_name: str", "- __password_hash: str", "- __is_active: bool"],
        ["+ verify_password(pwd): bool", "+ can_perform(perm): bool", "+ get_role(): str {abstract}", "+ get_permissions(): set", "+ describe_role(): str"],
        header_color="#1E3A8A", stereo="<<abstract>>"
    )

    _draw_uml_box(
        ax, 0.15, 5.1, 1.35, 1.65, "Administrator",
        ["- __clearance: int", "- __dept: str"],
        ["+ get_role()", "+ get_permissions()", "+ describe_role()"],
        header_color="#1D4ED8"
    )
    _draw_uml_box(
        ax, 1.60, 5.1, 1.25, 1.65, "Operator",
        ["- __badge: str", "- __station: str"],
        ["+ get_role()", "+ get_permissions()", "+ describe_role()"],
        header_color="#047857"
    )
    _draw_uml_box(
        ax, 2.95, 5.1, 1.25, 1.65, "Witness",
        ["- __case_ref: str", "- __anonymized: bool"],
        ["+ get_role()", "+ get_permissions()", "+ describe_role()"],
        header_color="#B45309"
    )

    # Inheritance arrows for User subclasses
    for cx in (0.82, 2.22, 3.57):
        ax.annotate(
            "", xy=(2.1, 7.6), xytext=(cx, 6.77),
            arrowprops=dict(arrowstyle="-|>,head_width=0.32,head_length=0.45", fc="white", ec="#0F172A", lw=1.2)
        )

    # IdentificationEngine (Central Facade using Composition)
    _draw_uml_box(
        ax, 5.0, 7.45, 4.3, 2.4, "IdentificationEngine",
        ["# _db: DatabaseManager", "# _processor: BaseImageProcessor", "# _matcher: BaseMatcher", "# _data_dir: str"],
        ["+ authenticate(user, pwd): User", "+ register_criminal_with_portrait()", "+ build_and_match_composite()", "+ update_case_status()", "+ export_match_report()"],
        header_color="#0F172A"
    )

    # BaseMatcher hierarchy (Right top)
    _draw_uml_box(
        ax, 10.6, 7.6, 4.5, 2.25, "BaseMatcher",
        ["# _region_weights: dict", "+ DEFAULT_WEIGHTS: dict"],
        ["+ match(comp, records): list", "+ score_region_slice(a, b) {abs}", "+ get_algorithm_name() {abs}"],
        header_color="#6D28D9", stereo="<<abstract>>"
    )
    _draw_uml_box(
        ax, 10.2, 5.15, 1.6, 1.55, "SliceFeatureMatcher",
        ["(NCC + lineage)"],
        ["+ score_region_slice()", "+ get_algorithm_name()"],
        header_color="#7C3AED"
    )
    _draw_uml_box(
        ax, 11.95, 5.15, 1.6, 1.55, "PixelHistogramMatcher",
        ["(32-bin RGB hist)"],
        ["+ score_region_slice()", "+ get_algorithm_name()"],
        header_color="#7C3AED"
    )
    _draw_uml_box(
        ax, 13.7, 5.15, 1.55, 1.55, "HybridCompositeMatcher",
        ["# _alpha: float", "# _feat, _pix"],
        ["+ score_region_slice()", "+ get_algorithm_name()"],
        header_color="#7C3AED"
    )
    for cx in (11.0, 12.75, 14.47):
        ax.annotate(
            "", xy=(12.85, 7.6), xytext=(cx, 6.72),
            arrowprops=dict(arrowstyle="-|>,head_width=0.32,head_length=0.45", fc="white", ec="#0F172A", lw=1.2)
        )

    # Row 2: CriminalRecord, FacialSlice, FaceComposite, MatchResult
    _draw_uml_box(
        ax, 0.35, 1.9, 3.5, 2.45, "CriminalRecord",
        ["- __criminal_id: str", "- __full_name: str", "- __age: int", "- __case_status: CaseStatus", "- __slices: dict"],
        ["+ transition_status(new_st)", "+ add_slice(slice: FacialSlice)", "+ get_slice(region)", "+ has_complete_slices(): bool"],
        header_color="#0F766E"
    )
    _draw_uml_box(
        ax, 4.75, 2.0, 3.1, 2.3, "FacialSlice",
        ["- __slice_id: str", "- __criminal_id: str", "- __region: FacialRegion", "- __image_path: str", "- __width, __height: int"],
        ["+ to_dict(): dict", "+ y_start_ratio: float", "+ y_end_ratio: float"],
        header_color="#0369A1"
    )
    _draw_uml_box(
        ax, 8.75, 2.0, 3.25, 2.3, "FaceComposite",
        ["- __composite_id: str", "- __created_by_user_id: str", "- __case_reference: str", "- __selected_slices: dict"],
        ["+ set_slice(region, slice)", "+ get_selected_slices(): dict", "+ is_complete(): bool"],
        header_color="#0369A1"
    )
    _draw_uml_box(
        ax, 12.55, 2.0, 2.65, 2.3, "MatchResult",
        ["- __criminal_id: str", "- __overall_score: float", "- __region_scores: dict", "- __confidence_tier: Enum"],
        ["+ to_flat_dict(): dict", "+ overall_score: float"],
        header_color="#BE123C"
    )

    # Row 3: BaseImageProcessor, DatabaseManager, BaseReportExporter
    _draw_uml_box(
        ax, 0.35, 0.15, 4.4, 1.35, "BaseImageProcessor -> EnhancedBlendedSlicer",
        ["# _target_width=300, _target_height=360"],
        ["+ slice_portrait()  + merge_slices()  [Proportional / Blended]"],
        header_color="#334155", stereo="<<abstract hierarchy>>"
    )
    _draw_uml_box(
        ax, 5.2, 0.15, 4.6, 1.35, "DatabaseManager (SQLite3)",
        ["- __db_path: str  (6 normalized tables + FK cascade)"],
        ["+ save_user() + save_criminal_record() + save_composite_and_matches()"],
        header_color="#334155"
    )
    _draw_uml_box(
        ax, 10.25, 0.15, 4.95, 1.35, "BaseReportExporter -> CSV / JSON / TXT Exporters",
        ["<<abstract>> + export(results, path, case_ref)"],
        ["+ CSVReportExporter  + JSONReportExporter  + TextSummaryExporter"],
        header_color="#334155", stereo="<<abstract hierarchy>>"
    )

    # Relationship lines with UML labels & multiplicities
    # CriminalRecord ◆----> FacialSlice (Composition 1 to 0..5)
    ax.annotate("", xy=(4.73, 3.15), xytext=(3.88, 3.15), arrowprops=dict(arrowstyle="->", ec="#0F172A", lw=1.4))
    ax.scatter([3.92], [3.15], marker="D", s=55, color="#0F172A", zorder=5)
    ax.text(4.30, 3.36, "composes", ha="center", fontsize=7, style="italic")
    ax.text(4.02, 2.95, "1", fontsize=7, fontweight="bold")
    ax.text(4.48, 2.95, "0..5", fontsize=7, fontweight="bold")

    # FaceComposite ◇----> FacialSlice (Aggregation 1 to 1..5)
    ax.annotate("", xy=(7.88, 3.15), xytext=(8.73, 3.15), arrowprops=dict(arrowstyle="->", ec="#0F172A", lw=1.4))
    ax.scatter([8.68], [3.15], marker="D", s=55, facecolors="white", edgecolors="#0F172A", lw=1.3, zorder=5)
    ax.text(8.30, 3.36, "aggregates", ha="center", fontsize=7, style="italic")
    ax.text(8.56, 2.95, "1", fontsize=7, fontweight="bold")
    ax.text(7.98, 2.95, "1..5", fontsize=7, fontweight="bold")

    # Engine -> Matcher (uses / composition)
    ax.annotate("", xy=(10.58, 8.65), xytext=(9.32, 8.65), arrowprops=dict(arrowstyle="->", ec="#0F172A", lw=1.4))
    ax.scatter([9.38], [8.65], marker="D", s=50, color="#0F172A", zorder=5)
    ax.text(9.95, 8.83, "uses (1)", ha="center", fontsize=7, style="italic")

    # Engine -> User (authenticates)
    ax.annotate("", xy=(3.93, 8.65), xytext=(4.98, 8.65), arrowprops=dict(arrowstyle="->", ec="#0F172A", lw=1.2, ls="--"))
    ax.text(4.45, 8.83, "authenticates", ha="center", fontsize=7, style="italic")

    # BaseMatcher -> MatchResult (produces 1..*)
    ax.annotate("", xy=(13.85, 4.33), xytext=(13.85, 5.13), arrowprops=dict(arrowstyle="->", ec="#0F172A", lw=1.2, ls="--"))
    ax.text(14.32, 4.72, "produces\n1..*", ha="center", fontsize=7, style="italic")

    # Legend strip at bottom-right
    ax.text(
        7.75,
        4.66,
        "Legend:  —|> Inheritance   |   ◆—> Composition (strict ownership)   |   ◇—> Aggregation (shared reference)   |   -- > Dependency",
        ha="center",
        va="center",
        fontsize=8,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F1F5F9", edgecolor="#94A3B8"),
    )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def generate_architecture_diagram(output_path):
    """Render the 5-Layer Software Architecture diagram of CFIS."""
    fig, ax = plt.subplots(figsize=(12.5, 7.6), dpi=180)
    ax.set_xlim(0, 12.5)
    ax.set_ylim(0, 7.6)
    ax.axis("off")

    ax.text(
        6.25,
        7.25,
        "CFIS Layered Object-Oriented System Architecture",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#0F172A",
    )

    layers = [
        (
            5.85, "#1E3A8A", "1. Presentation & Interactive Dashboard Layer (cfis/gui/)",
            ["Role-Based Login Screen", "Eyewitness Reconstruction Canvas", "Suspect Slicer & Dossier Tab", "Matplotlib Analytics & Admin Audit"]
        ),
        (
            4.55, "#0F766E", "2. Application Service & Orchestration Layer (cfis/services/)",
            ["IdentificationEngine Facade", "RBAC Permission Enforcement", "Polymorphic Report Exporters (CSV/JSON/TXT)"]
        ),
        (
            3.25, "#6D28D9", "3. Processing & Algorithmic Analytics Layer (cfis/processing/, cfis/matching/)",
            ["BaseImageProcessor\n(Pillow + NumPy)", "Proportional &\nSeam-Blended Slicers", "BaseMatcher\n(Feature, Histogram, Hybrid)", "Pandas Similarity\nMatrix Analyzer"]
        ),
        (
            1.95, "#B45309", "4. Core OOP Domain Models & Integrity Layer (cfis/models/, cfis/exceptions.py)",
            ["User Hierarchy (Admin/Operator/Witness)", "CriminalRecord + CaseStatus State Machine", "FacialSlice & FaceComposite", "MatchResult & Custom Exceptions"]
        ),
        (
            0.65, "#334155", "5. Persistence & Forensic Storage Layer (cfis/database/, data/)",
            ["DatabaseManager (SQLite3 + FK Cascade)", "6 Normalized Tables & Audit Trail", "Portrait, Slice & Composite Image Vault"]
        ),
    ]

    for y, color, title, items in layers:
        outer = FancyBboxPatch(
            (0.45, y), 11.6, 1.02,
            boxstyle="round,pad=0.03,rounding_size=0.10",
            edgecolor=color, facecolor="#F8FAFC", linewidth=1.8
        )
        ax.add_patch(outer)
        hdr = FancyBboxPatch(
            (0.45, y + 0.66), 11.6, 0.36,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            edgecolor=color, facecolor=color, linewidth=1.0
        )
        ax.add_patch(hdr)
        ax.text(0.65, y + 0.84, title, va="center", ha="left", fontsize=9.2, fontweight="bold", color="white")

        n = len(items)
        span = 11.1 / n
        for idx, item in enumerate(items):
            bx = 0.70 + idx * span
            inner = FancyBboxPatch(
                (bx, y + 0.11), span - 0.18, 0.44,
                boxstyle="round,pad=0.02,rounding_size=0.06",
                edgecolor="#CBD5E1", facecolor="#FFFFFF", linewidth=1.0
            )
            ax.add_patch(inner)
            ax.text(bx + (span - 0.18) / 2.0, y + 0.33, item, va="center", ha="center", fontsize=7.6, color="#0F172A", fontweight="bold")

    # Vertical bidirectional arrows connecting adjacent layers
    for arrow_y in (5.84, 4.54, 3.24, 1.94):
        ax.annotate(
            "", xy=(6.25, arrow_y - 0.25), xytext=(6.25, arrow_y),
            arrowprops=dict(arrowstyle="<->", color="#475569", lw=1.8)
        )

    fig.tight_layout()
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def generate_erd_diagram(output_path):
    """Render the Entity-Relationship Diagram for the 6 SQLite tables."""
    fig, ax = plt.subplots(figsize=(13.0, 6.8), dpi=180)
    ax.set_xlim(0, 13.0)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    ax.text(
        6.5, 6.45,
        "CFIS Relational Database Schema (SQLite3 Entity-Relationship Diagram)",
        ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0F172A"
    )

    tables = [
        (0.4, 3.6, 3.4, 2.3, "users", "#1E3A8A", [
            "PK  user_id (TEXT)",
            "UQ  username (TEXT)",
            "    full_name (TEXT)",
            "    role (CHECK 3 roles)",
            "    password_hash (TEXT)",
            "    is_active (INT)",
            "    metadata_json (TEXT)",
        ]),
        (4.7, 3.6, 3.6, 2.3, "composites", "#0369A1", [
            "PK  composite_id (TEXT)",
            "FK  created_by_user_id",
            "    case_reference (TEXT)",
            "    selected_slices_json",
            "    merged_image_path",
            "    created_at (TEXT)",
        ]),
        (9.1, 3.6, 3.5, 2.3, "match_history", "#BE123C", [
            "PK  match_id (INT AUTO)",
            "FK  composite_id (CASCADE)",
            "FK  criminal_id (CASCADE)",
            "    overall_score (0..100)",
            "    matcher_name (TEXT)",
            "    region_scores_json",
            "    matched_at (TEXT)",
        ]),
        (0.4, 0.5, 3.6, 2.4, "criminal_records", "#0F766E", [
            "PK  criminal_id (TEXT)",
            "    full_name, alias",
            "    age (CHECK 12..120)",
            "    gender, crime_category",
            "    risk_level, case_status",
            "    portrait_path, notes",
            "    created_at (TEXT)",
        ]),
        (4.8, 0.5, 3.6, 2.4, "facial_slices", "#047857", [
            "PK  slice_id (TEXT)",
            "FK  criminal_id (CASCADE)",
            "UQ  (criminal_id, region)",
            "    image_path (TEXT)",
            "    width, height (>0)",
            "    y_start_ratio, y_end_ratio",
            "    feature_label (TEXT)",
        ]),
        (9.1, 0.5, 3.5, 2.4, "audit_logs", "#334155", [
            "PK  log_id (INT AUTO)",
            "    timestamp (TEXT)",
            "    username (TEXT)",
            "    role (TEXT)",
            "    action (TEXT)",
            "    details (TEXT)",
        ]),
    ]

    for x, y, w, h, name, color, cols in tables:
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", edgecolor="#0F172A", facecolor="white", lw=1.3)
        ax.add_patch(box)
        hdr = FancyBboxPatch((x, y + h - 0.40), w, 0.40, boxstyle="round,pad=0.02,rounding_size=0.06", edgecolor="#0F172A", facecolor=color, lw=1.1)
        ax.add_patch(hdr)
        ax.text(x + w / 2.0, y + h - 0.20, name, ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        ax.text(x + 0.12, y + h - 0.50, "\n".join(cols), ha="left", va="top", fontsize=7.2, family="monospace", color="#1E293B", linespacing=1.3)

    # Relationships
    ax.annotate("", xy=(4.68, 4.75), xytext=(3.82, 4.75), arrowprops=dict(arrowstyle="->", lw=1.4, color="#0F172A"))
    ax.text(4.25, 4.95, "1 : N", ha="center", fontsize=7.5, fontweight="bold")

    ax.annotate("", xy=(9.08, 4.75), xytext=(8.32, 4.75), arrowprops=dict(arrowstyle="->", lw=1.4, color="#0F172A"))
    ax.text(8.70, 4.95, "1 : N", ha="center", fontsize=7.5, fontweight="bold")

    ax.annotate("", xy=(4.78, 1.7), xytext=(4.02, 1.7), arrowprops=dict(arrowstyle="->", lw=1.4, color="#0F172A"))
    ax.text(4.40, 1.9, "1 : 5", ha="center", fontsize=7.5, fontweight="bold")

    # criminal_records -> match_history
    ax.annotate("", xy=(10.5, 3.58), xytext=(2.4, 2.92), arrowprops=dict(arrowstyle="->", lw=1.2, ls="--", color="#475569", connectionstyle="arc3,rad=-0.12"))
    ax.text(6.6, 3.22, "criminal_id FK (1 : N)", ha="center", fontsize=7.2, color="#475569", style="italic")

    fig.tight_layout()
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def generate_evaluation_chart(output_path):
    """Run live benchmark experiments on CFIS and render the evaluation chart."""
    data_dir = os.path.join(PROJECT_ROOT, "data")
    engine = IdentificationEngine(data_dir=data_dir, auto_seed=True)
    records = engine.db.list_criminal_records()
    target = records[0]  # Marcus Okello
    distractor = records[1]

    # Scenario A: Exact 5/5 reconstruction
    comp_exact = FaceComposite("CMP-EVAL-5", "USR-OP-01", selected_slices=target.get_all_slices())
    # Scenario B: 4/5 correct slices
    s4 = target.get_all_slices()
    s4[FacialRegion.JAW_CHIN] = distractor.get_slice(FacialRegion.JAW_CHIN)
    comp_4 = FaceComposite("CMP-EVAL-4", "USR-OP-01", selected_slices=s4)
    # Scenario C: 3/5 correct slices
    s3 = dict(s4)
    s3[FacialRegion.HAIR_FOREHEAD] = distractor.get_slice(FacialRegion.HAIR_FOREHEAD)
    comp_3 = FaceComposite("CMP-EVAL-3", "USR-OP-01", selected_slices=s3)

    matchers = [
        ("SliceFeature", SliceFeatureMatcher()),
        ("PixelHistogram", PixelHistogramMatcher()),
        ("Hybrid (65/35)", HybridCompositeMatcher()),
    ]

    scenarios = [("5/5 Exact", comp_exact), ("4/5 Partial", comp_4), ("3/5 Partial", comp_3)]
    scores_by_matcher = {name: [] for name, _ in matchers}
    for _, comp in scenarios:
        for name, matcher in matchers:
            ranked = matcher.match(comp, records)
            top_hit = next(r for r in ranked if r.criminal_id == target.criminal_id)
            scores_by_matcher[name].append(top_hit.overall_score)

    hybrid_exact = HybridCompositeMatcher().match(comp_exact, records)
    df = SimilarityMatrixAnalyzer.build_matrix_dataframe(hybrid_exact)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), dpi=180)

    # Subplot 1: Grouped Bar Chart across matchers and recall levels
    x = np.arange(len(scenarios))
    width = 0.24
    palette = ["#2563EB", "#0F766E", "#7C3AED"]
    for idx, (name, _) in enumerate(matchers):
        vals = scores_by_matcher[name]
        bars = ax1.bar(x + (idx - 1) * width, vals, width, label=name, color=palette[idx])
        for b, v in zip(bars, vals):
            ax1.text(b.get_x() + b.get_width() / 2.0, v + 1.0, "{0:.1f}%".format(v), ha="center", va="bottom", fontsize=7.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels([s[0] for s in scenarios], fontsize=9.5, fontweight="bold")
    ax1.set_ylim(0, 112)
    ax1.set_ylabel("Target Suspect Match Score (%)", fontsize=9.5)
    ax1.set_title("Polymorphic Matcher Accuracy Across Recall Scenarios", fontweight="bold", fontsize=10.5)
    ax1.axhline(99.0, color="#DC2626", linestyle="--", linewidth=1.0, label="99% Target Benchmark")
    ax1.legend(loc="lower left", fontsize=8)
    ax1.grid(axis="y", alpha=0.3)

    # Subplot 2: Heatmap of Top-10 Hybrid Similarity Matrix on Exact Reconstruction
    top_df = df.head(10)
    region_cols = [r.value for r in FacialRegion.ordered_regions()]
    matrix = top_df[region_cols].to_numpy(dtype=np.float32)
    im = ax2.imshow(matrix, cmap="YlGnBu", aspect="auto", vmin=0, vmax=100)
    ax2.set_xticks(range(5))
    ax2.set_xticklabels(["Hair", "Eyes", "Nose", "Lips", "Jaw"], fontsize=9)
    ax2.set_yticks(range(len(top_df)))
    ax2.set_yticklabels(
        ["{0} ({1:.1f}%)".format(r["criminal_id"], r["overall_score"]) for _, r in top_df.iterrows()],
        fontsize=8.5,
    )
    ax2.set_title("Hybrid Regional Similarity Matrix (Top 10 of {0} Real Portraits)".format(len(df)), fontweight="bold", fontsize=10.0)
    for r_i in range(matrix.shape[0]):
        for c_i in range(matrix.shape[1]):
            v = matrix[r_i, c_i]
            ax2.text(c_i, r_i, "{0:.1f}".format(v), ha="center", va="center", fontsize=7.5, color="white" if v > 62 else "#0F172A")
    fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04, label="Similarity (%)")

    fig.tight_layout()
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    out_dir = os.path.join(PROJECT_ROOT, "docs", "diagrams")
    os.makedirs(out_dir, exist_ok=True)
    generate_uml_class_diagram(os.path.join(out_dir, "uml_class_diagram.png"))
    generate_architecture_diagram(os.path.join(out_dir, "system_architecture.png"))
    generate_erd_diagram(os.path.join(out_dir, "erd_schema.png"))
    generate_evaluation_chart(os.path.join(out_dir, "evaluation_results.png"))
    print("Generated all 4 diagrams in: {0}".format(out_dir))


if __name__ == "__main__":
    main()
