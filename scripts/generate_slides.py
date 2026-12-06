"""
Generates a polished 11-slide widescreen (16:9) PowerPoint presentation
(docs/CFIS_Project_Presentation.pptx) for defending the Criminal Face
Identification System (CFIS) project across CSC8101 and OOP Milestones 1-5.

Includes embedded UML, Architecture, ERD, and real Kaggle CelebA Evaluation
figures plus structured presenter notes on every slide.
"""

import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Palette
NAVY_DARK = RGBColor(0x0F, 0x17, 0x2A)
BLUE_PRIMARY = RGBColor(0x1E, 0x3A, 0x8A)
BLUE_ACCENT = RGBColor(0x25, 0x63, 0xEB)
TEAL_ACCENT = RGBColor(0x0F, 0x76, 0x6E)
PURPLE_ACCENT = RGBColor(0x6D, 0x28, 0xD9)
AMBER_ACCENT = RGBColor(0xB4, 0x53, 0x09)
CRIMSON_ACCENT = RGBColor(0xBE, 0x12, 0x3C)
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)
CARD_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
TEXT_DARK = RGBColor(0x0F, 0x17, 0x2A)
TEXT_BODY = RGBColor(0x33, 0x41, 0x55)
TEXT_MUTED = RGBColor(0x64, 0x74, 0x8B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SKY_LIGHT = RGBColor(0xDB, 0xEA, 0xFE)

FONT_NAME = "Trebuchet MS"


def _set_slide_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(slide, left, top, width, height, fill_color, border_color=None, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1.0)
    else:
        shape.line.fill.background()
    if rounded:
        try:
            shape.adjustments[0] = 0.04
        except Exception:
            pass
    return shape


def _add_textbox(
    slide,
    left,
    top,
    width,
    height,
    text,
    font_size=14,
    bold=False,
    color=TEXT_BODY,
    align=PP_ALIGN.LEFT,
    font_name=FONT_NAME,
):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _add_bullets(slide, left, top, width, height, items, font_size=13.5, color=TEXT_BODY):
    """Add formatted bullet items where each item is (bold_prefix, regular_text)."""
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)

    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        p.line_spacing = 1.18

        r_bullet = p.add_run()
        r_bullet.text = "\u2022  "
        r_bullet.font.name = FONT_NAME
        r_bullet.font.size = Pt(font_size)
        r_bullet.font.bold = True
        r_bullet.font.color.rgb = BLUE_ACCENT

        if lead:
            r_lead = p.add_run()
            r_lead.text = lead
            r_lead.font.name = FONT_NAME
            r_lead.font.size = Pt(font_size)
            r_lead.font.bold = True
            r_lead.font.color.rgb = TEXT_DARK

        r_body = p.add_run()
        r_body.text = body
        r_body.font.name = FONT_NAME
        r_body.font.size = Pt(font_size)
        r_body.font.color.rgb = color
    return tb


def _add_header_and_footer(slide, title, subtitle, badge_text, slide_num, total_slides):
    _set_slide_bg(slide, BG_LIGHT)
    # Top navy header bar
    _add_rect(slide, Inches(0), Inches(0), Inches(13.333), Inches(1.12), NAVY_DARK, rounded=False)
    # Accent stripe under header
    _add_rect(slide, Inches(0), Inches(1.12), Inches(13.333), Inches(0.06), BLUE_ACCENT, rounded=False)

    _add_textbox(
        slide, Inches(0.5), Inches(0.14), Inches(9.5), Inches(0.52),
        title, font_size=24, bold=True, color=WHITE
    )
    _add_textbox(
        slide, Inches(0.5), Inches(0.66), Inches(9.5), Inches(0.36),
        subtitle, font_size=12, bold=False, color=SKY_LIGHT
    )

    if badge_text:
        badge = _add_rect(
            slide, Inches(10.15), Inches(0.28), Inches(2.75), Inches(0.52),
            BLUE_ACCENT, rounded=True
        )
        badge.text_frame.word_wrap = True
        badge.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = badge.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = badge_text
        r.font.name = FONT_NAME
        r.font.size = Pt(11)
        r.font.bold = True
        r.font.color.rgb = WHITE

    # Footer bar
    _add_rect(slide, Inches(0), Inches(7.08), Inches(13.333), Inches(0.42), RGBColor(0xE2, 0xE8, 0xF0), rounded=False)
    _add_textbox(
        slide, Inches(0.5), Inches(7.13), Inches(9.0), Inches(0.3),
        "Uganda Christian University  |  CSC8101 OOP Project: Criminal Face Identification System (Kisomose Tonny)",
        font_size=10, color=TEXT_MUTED
    )
    _add_textbox(
        slide, Inches(11.4), Inches(7.13), Inches(1.45), Inches(0.3),
        "Slide {0} / {1}".format(slide_num, total_slides),
        font_size=10, bold=True, color=NAVY_DARK, align=PP_ALIGN.RIGHT
    )


def _add_notes(slide, text):
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text


def _add_card(slide, left, top, width, height, title, header_color=BLUE_PRIMARY):
    _add_rect(slide, left, top, width, height, CARD_BG, border_color=CARD_BORDER, rounded=True)
    hdr = _add_rect(slide, left, top, width, Inches(0.46), header_color, rounded=False)
    hdr.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = hdr.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = "   " + title
    r.font.name = FONT_NAME
    r.font.size = Pt(13.5)
    r.font.bold = True
    r.font.color.rgb = WHITE


def build_presentation(output_path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    diagrams_dir = os.path.join(PROJECT_ROOT, "docs", "diagrams")
    total_slides = 11

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    _set_slide_bg(s1, NAVY_DARK)
    _add_rect(s1, Inches(0), Inches(0), Inches(0.28), Inches(7.5), BLUE_ACCENT, rounded=False)
    _add_rect(s1, Inches(0.28), Inches(0), Inches(0.08), Inches(7.5), TEAL_ACCENT, rounded=False)

    _add_textbox(
        s1, Inches(0.95), Inches(0.85), Inches(11.5), Inches(0.45),
        "UGANDA CHRISTIAN UNIVERSITY  |  FACULTY OF ENGINEERING, DESIGN & TECHNOLOGY",
        font_size=13, bold=True, color=SKY_LIGHT
    )
    _add_textbox(
        s1, Inches(0.95), Inches(1.65), Inches(11.5), Inches(1.75),
        "Criminal Face Identification System (CFIS)\nwith Object-Oriented Architecture",
        font_size=38, bold=True, color=WHITE
    )
    _add_textbox(
        s1, Inches(0.95), Inches(3.55), Inches(10.8), Inches(0.85),
        "Bridging Eyewitness Memory Recall with Automated Facial Slicing, Interactive\n"
        "Composite Reconstruction, and Algorithmic Similarity Scoring Matrices in Python",
        font_size=17, color=RGBColor(0xCB, 0xD5, 0xE1)
    )

    # Metadata strip box
    _add_rect(s1, Inches(0.95), Inches(4.85), Inches(11.4), Inches(1.45), RGBColor(0x1E, 0x29, 0x3B), border_color=BLUE_ACCENT)
    _add_textbox(
        s1, Inches(1.2), Inches(5.00), Inches(5.5), Inches(1.15),
        "Presenter:  KISOMOSE TONNY\n"
        "Program:    MSc. Computer Science (Year 1, Sem 1)\n"
        "Course:     CSC8101 / CSC2105 — Object-Oriented Programming",
        font_size=13.5, color=WHITE
    )
    _add_textbox(
        s1, Inches(6.9), Inches(5.00), Inches(5.2), Inches(1.15),
        "Exam Type:  100% Project-Based Examination (Advent 2026)\n"
        "GitHub:     github.com/kisomose/criminal-face-identification-system\n"
        "Dataset:    20 Aligned Kaggle CelebA Real Portraits (100 Slices)",
        font_size=13.5, color=SKY_LIGHT
    )
    _add_notes(
        s1,
        "Welcome examiners. Today I present the Criminal Face Identification System (CFIS), "
        "a complete Python Object-Oriented software system addressing CSC8101 and all 5 OOP "
        "examination milestones, validated on real human portraits from the Kaggle CelebA dataset."
    )

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT, MOTIVATION & OBJECTIVES
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s2,
        "Problem Statement, Motivation & Core Objectives",
        "Bridging subjective eyewitness memory recall with structured forensic database retrieval",
        "PROPOSAL ALIGNMENT",
        2,
        total_slides,
    )

    _add_card(s2, Inches(0.5), Inches(1.45), Inches(5.9), Inches(5.3), "The Real-World Forensic Challenge", CRIMSON_ACCENT)
    _add_bullets(
        s2, Inches(0.68), Inches(2.05), Inches(5.55), Inches(4.5),
        [
            ("Low-Quality Surveillance: ", "CCTV footage is frequently blurred, poorly lit, occluded, or too low-resolution for automated face recognition."),
            ("Verbal Recall Bottleneck: ", "Eyewitnesses struggle to describe facial geometry verbally or guide slow freehand forensic sketching."),
            ("Disconnected Workflows: ", "Manual composite sketches are disconnected from searchable criminal databases, delaying suspect identification."),
            ("Bias & Privacy Risks: ", "Exposing witnesses directly to raw suspect mugshot books introduces cognitive confirmation bias."),
        ],
        font_size=13.5,
    )

    _add_card(s2, Inches(6.85), Inches(1.45), Inches(5.98), Inches(5.3), "CFIS Objectives & Delivered Capabilities", TEAL_ACCENT)
    _add_bullets(
        s2, Inches(7.03), Inches(2.05), Inches(5.62), Inches(4.5),
        [
            ("5-Band Anatomical Slicing: ", "Segment suspect portraits into hair/forehead, eyes/eyebrows, nose, lips/mouth, and jaw/chin slices."),
            ("Interactive Reconstruction Canvas: ", "Role-based Tkinter dashboard letting witnesses assemble faces in real time with seam blending."),
            ("Algorithmic Similarity Matrices: ", "NumPy & Pandas weighted scoring matchers achieving 99.53% exact accuracy (+51.23% margin)."),
            ("Master's-Level OOP Architecture: ", "Strict encapsulation, ABC abstraction, shallow inheritance, polymorphism, and SQLite data integrity."),
            ("Real-Data Validation: ", "Benchmarked on 20 diverse frontal portraits from Kaggle CelebA (100 real photographic slices)."),
        ],
        font_size=13.2,
    )
    _add_notes(
        s2,
        "Highlight why the system matters: eyewitnesses recognize facial parts far more accurately "
        "than they can describe them verbally. CFIS turns visual selection into ranked database predictions."
    )

    # =========================================================================
    # SLIDE 3: LAYERED ARCHITECTURE & TECH STACK
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s3,
        "Layered System Architecture & Technology Stack",
        "Decoupled 5-tier Python package enforcing clean separation of concerns",
        "CSC8101 MILESTONE 2",
        3,
        total_slides,
    )

    arch_img = os.path.join(diagrams_dir, "system_architecture.png")
    if os.path.isfile(arch_img):
        s3.shapes.add_picture(arch_img, Inches(0.45), Inches(1.42), width=Inches(8.55))

    _add_card(s3, Inches(9.2), Inches(1.45), Inches(3.65), Inches(5.35), "Technology Stack", BLUE_PRIMARY)
    _add_bullets(
        s3, Inches(9.35), Inches(2.02), Inches(3.35), Inches(4.65),
        [
            ("Language: ", "Python 3.14 (OOP, ABCs, Enums, strict .format() style)"),
            ("GUI Dashboard: ", "Tkinter + ttk + Pillow ImageTk"),
            ("Image Processing: ", "Pillow (PIL) + NumPy seam feathering"),
            ("Matching & Data: ", "NumPy vectors, Pandas DataFrames, Matplotlib"),
            ("Database: ", "SQLite3 (6 tables, FK cascades, audit trail)"),
            ("Real Dataset: ", "Kaggle CelebA aligned faces + landmarks CSV"),
            ("Testing: ", "Pytest (15 automated unit & E2E tests)"),
        ],
        font_size=12.2,
    )
    _add_notes(
        s3,
        "Walk top-to-bottom through the 5 layers: Presentation GUI -> IdentificationEngine Facade "
        "-> Processing & Matching Algorithms -> Core OOP Domain Models -> SQLite Persistence."
    )

    # =========================================================================
    # SLIDE 4: MILESTONE 1 - UML CLASS DIAGRAM & RELATIONSHIPS
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s4,
        "Milestone 1: Object-Oriented Design & UML Class Diagram",
        "Complete class structure, attribute visibility (-, #, +), relationships, and multiplicities",
        "OOP MILESTONE 1",
        4,
        total_slides,
    )

    uml_img = os.path.join(diagrams_dir, "uml_class_diagram.png")
    if os.path.isfile(uml_img):
        s4.shapes.add_picture(uml_img, Inches(0.55), Inches(1.26), height=Inches(4.78))

    # Key relationships callout strip at bottom
    _add_rect(s4, Inches(0.45), Inches(6.12), Inches(12.43), Inches(0.84), CARD_BG, border_color=BLUE_PRIMARY)
    _add_textbox(
        s4, Inches(0.62), Inches(6.18), Inches(12.1), Inches(0.72),
        "Key UML Relationships Explained:\n"
        "• Inheritance (—|>): User -> Admin/Operator/Witness; BaseMatcher -> 3 Matchers; BaseImageProcessor -> 3 Slicers; BaseReportExporter -> CSV/JSON/TXT.\n"
        "• Composition (◆-> 1 : 0..5): CriminalRecord strictly owns its FacialSlices (deleting record cascades).   "
        "• Aggregation (◇-> 1 : 1..5): FaceComposite references slices without owning them.",
        font_size=11.0, color=TEXT_DARK
    )
    _add_notes(
        s4,
        "Point directly to the difference between Composition (CriminalRecord owns FacialSlice, "
        "cascade delete) and Aggregation (FaceComposite borrows FacialSlice references, deleting "
        "a composite keeps slices safe in the catalog)."
    )

    # =========================================================================
    # SLIDE 5: MILESTONE 2 - ENCAPSULATION & ABSTRACTION
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s5,
        "Milestone 2: Encapsulation, Abstraction & Data Validation",
        "Protecting internal state via private attributes, controlled properties, and clean ABC contracts",
        "OOP MILESTONE 2",
        5,
        total_slides,
    )

    _add_card(s5, Inches(0.5), Inches(1.42), Inches(6.0), Inches(5.4), "Encapsulation & Defensive Validation", BLUE_PRIMARY)
    _add_bullets(
        s5, Inches(0.68), Inches(1.98), Inches(5.65), Inches(4.7),
        [
            ("Private State (__attr): ", "Sensitive fields (__password_hash, __case_status, __slices, __overall_score) are strictly name-mangled."),
            ("Cryptographic Hashing: ", "User._hash_password() applies 100,000-round PBKDF2-HMAC-SHA256; plaintext passwords are never stored."),
            ("Validated @property Setters: ", "Reject empty names, negative/out-of-range ages (12-120), invalid genders, and bad crop ratios."),
            ("Numeric Bounds Integrity: ", "BaseMatcher enforces region weights summing to 1.0; MatchResult bounds scores strictly in [0.0, 100.0]."),
            ("Custom Exception Hierarchy: ", "CFISException -> ValidationError, AuthenticationError, AuthorizationError, IllegalStateTransitionError."),
        ],
        font_size=13.0,
    )

    _add_card(s5, Inches(6.8), Inches(1.42), Inches(6.03), Inches(5.4), "Abstraction via Clean Public Interfaces", TEAL_ACCENT)
    _add_bullets(
        s5, Inches(6.98), Inches(1.98), Inches(5.68), Inches(2.05),
        [
            ("4 Abstract Base Classes (abc.ABC): ", "User, BaseImageProcessor, BaseMatcher, and BaseReportExporter hide low-level SQL, Pillow, and NumPy internals."),
            ("Facade Abstraction: ", "IdentificationEngine exposes high-level methods like build_and_match_composite() to the GUI."),
        ],
        font_size=13.0,
    )

    # Code box demonstrating encapsulation & validation without f-strings
    _add_rect(s5, Inches(7.0), Inches(4.15), Inches(5.62), Inches(2.45), NAVY_DARK, rounded=True)
    code_snippet = (
        "class CriminalRecord:\n"
        "    def transition_status(self, new_status, match_confidence=None):\n"
        "        target = CaseStatus.from_value(new_status)\n"
        "        if target not in ALLOWED_CASE_TRANSITIONS[self.__case_status]:\n"
        "            raise IllegalStateTransitionError(\n"
        "                \"Cannot move {0} -> {1}\".format(self.__case_status, target)\n"
        "            )\n"
        "        if target == CaseStatus.IDENTIFIED and match_confidence < 50.0:\n"
        "            raise ValidationError(\"Requires confidence >= 50.0%\")\n"
        "        self.__case_status = target"
    )
    _add_textbox(
        s5, Inches(7.12), Inches(4.23), Inches(5.38), Inches(2.3),
        code_snippet, font_size=10.2, color=SKY_LIGHT, font_name="Consolas"
    )
    _add_notes(
        s5,
        "Emphasize how encapsulation prevents invalid states before data ever reaches SQLite, "
        "and how ABC contracts guarantee callers never touch raw SQL or pixel arrays."
    )

    # =========================================================================
    # SLIDE 6: MILESTONE 3 - INHERITANCE, REUSABILITY & DESIGN RISK
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s6,
        "Milestone 3: Inheritance, Code Reusability & Risk Mitigation",
        "Natural domain hierarchies maximizing reuse while actively avoiding inheritance pitfalls",
        "OOP MILESTONE 3",
        6,
        total_slides,
    )

    hier_cards = [
        (Inches(0.5), BLUE_PRIMARY, "1. User Hierarchy", "Base: User(ABC)\nSubclasses: Administrator,\nOperator, Witness\nReuses: PBKDF2 auth,\nvalidation, require_permission()"),
        (Inches(3.68), TEAL_ACCENT, "2. Image Processors", "Base: BaseImageProcessor\nSubclasses: Proportional,\nEnhancedBlended,\nLandmarkAlignedSlicer\nReuses: RGB fit & band crops"),
        (Inches(6.86), PURPLE_ACCENT, "3. Matching Engine", "Base: BaseMatcher(ABC)\nSubclasses: SliceFeature,\nPixelHistogram,\nHybridCompositeMatcher\nReuses: Weighted rank template"),
        (Inches(10.04), AMBER_ACCENT, "4. Report Exporters", "Base: BaseReportExporter\nSubclasses: CSV, JSON,\nTextSummaryExporter\nReuses: Path validation &\ndirectory creation"),
    ]
    for left_x, col, title, body in hier_cards:
        _add_card(s6, left_x, Inches(1.42), Inches(2.85), Inches(2.65), title, col)
        _add_textbox(s6, left_x + Inches(0.12), Inches(1.98), Inches(2.62), Inches(2.0), body, font_size=11.8, color=TEXT_BODY)

    # Highlighted Risk Mitigation Box (Explicit OOP Milestone 3 Rubric Requirement!)
    _add_card(s6, Inches(0.5), Inches(4.32), Inches(12.38), Inches(2.5), "Inheritance Design Risk Discussed & How CFIS Avoided It", CRIMSON_ACCENT)
    _add_bullets(
        s6, Inches(0.7), Inches(4.88), Inches(11.95), Inches(1.85),
        [
            ("Identified Risk — Fragile Base Class & Deep Hierarchy Tight Coupling: ",
             "Deep multi-level inheritance (e.g., making IdentificationEngine inherit from DatabaseManager and Matcher) causes base-class edits to break unrelated subclasses and violates the Liskov Substitution Principle (LSP)."),
            ("Mitigation 1 — Shallow 2-Level ABC Trees: ",
             "All hierarchies stay strictly shallow beneath explicit @abstractmethod contracts, guaranteeing safe subclass substitution."),
            ("Mitigation 2 — Composition over Inheritance: ",
             "IdentificationEngine and HybridCompositeMatcher inject collaborators (_db, _processor, _matcher) at runtime rather than subclassing them."),
        ],
        font_size=12.8,
    )
    _add_notes(
        s6,
        "Directly address Milestone 3's rubric question: discuss the Fragile Base Class / tight coupling "
        "risk and show how IdentificationEngine uses Composition over Inheritance to stay decoupled."
    )

    # =========================================================================
    # SLIDE 7: MILESTONE 4 - POLYMORPHISM & EXTENSIBILITY
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s7,
        "Milestone 4: Polymorphism & Open/Closed Extensibility",
        "Treating diverse subclasses uniformly through shared interfaces for zero-friction extension",
        "OOP MILESTONE 4",
        7,
        total_slides,
    )

    _add_card(s7, Inches(0.5), Inches(1.42), Inches(6.05), Inches(5.4), "Uniform Polymorphic Dispatch Across CFIS", PURPLE_ACCENT)
    _add_bullets(
        s7, Inches(0.68), Inches(1.98), Inches(5.7), Inches(4.7),
        [
            ("Role-Adaptive UI & Security: ", "Dashboard invokes user.get_dashboard_tabs(), user.describe_role(), and user.can_perform() uniformly on any User subclass—Witness automatically gets 1 anonymized tab while Admin unlocks all 4."),
            ("Runtime Strategy Swapping: ", "Operators switch between SliceFeatureMatcher, PixelHistogramMatcher, and HybridCompositeMatcher via engine.set_matcher() with zero GUI changes."),
            ("Real-Photo Slicer Extension: ", "Adding LandmarkAlignedSlicer for Kaggle CelebA required zero edits to IdentificationEngine's matching pipeline."),
            ("Pluggable Exporters: ", "CSV, JSON, TXT, and custom MarkdownReportExporter share one uniform export(results, path, case_ref) interface."),
        ],
        font_size=12.8,
    )

    _add_card(s7, Inches(6.82), Inches(1.42), Inches(6.02), Inches(5.4), "Live Extensibility Proof (Zero Engine Edits)", BLUE_PRIMARY)
    poly_code = (
        "# Any new BaseMatcher subclass plugs in seamlessly:\n"
        "class WeightedEyesBoostMatcher(BaseMatcher):\n"
        "    def get_algorithm_name(self):\n"
        "        return \"WeightedEyesBoostMatcher\"\n\n"
        "    def score_region_slice(self, comp_slice, rec_slice):\n"
        "        return 99.5 if comp_slice.slice_id == rec_slice.slice_id else 42.0\n\n"
        "# Uniform polymorphic loop across all strategies:\n"
        "for matcher in [\n"
        "    SliceFeatureMatcher(),\n"
        "    PixelHistogramMatcher(),\n"
        "    HybridCompositeMatcher(),\n"
        "    WeightedEyesBoostMatcher(),\n"
        "]:\n"
        "    ranked = matcher.match(composite, records)\n"
        "    print(matcher.get_algorithm_name(), ranked[0].overall_score)"
    )
    _add_rect(s7, Inches(7.02), Inches(2.05), Inches(5.62), Inches(4.52), NAVY_DARK, rounded=True)
    _add_textbox(
        s7, Inches(7.16), Inches(2.15), Inches(5.36), Inches(4.32),
        poly_code, font_size=10.6, color=SKY_LIGHT, font_name="Consolas"
    )
    _add_notes(
        s7,
        "Walk through how the same for-loop handles all 3 built-in matchers AND a newly added "
        "matcher subclass without modifying IdentificationEngine — proving the Open/Closed Principle."
    )

    # =========================================================================
    # SLIDE 8: REAL DATA INTEGRATION (CELEBA) & SQLITE PERSISTENCE
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s8,
        "Real CelebA Dataset Pipeline & Relational SQLite3 Schema",
        "Landmark-aligned facial slicing on real human portraits persisted with strict integrity constraints",
        "REAL DATA & DB",
        8,
        total_slides,
    )

    erd_img = os.path.join(diagrams_dir, "erd_schema.png")
    if os.path.isfile(erd_img):
        s8.shapes.add_picture(erd_img, Inches(0.45), Inches(1.42), width=Inches(7.65))

    _add_card(s8, Inches(8.3), Inches(1.42), Inches(4.55), Inches(5.4), "Kaggle CelebA Integration", TEAL_ACCENT)
    _add_bullets(
        s8, Inches(8.46), Inches(1.98), Inches(4.25), Inches(4.7),
        [
            ("Landmark Alignment: ", "Uses official eye & nose coordinates to frame 20 crisp frontal portraits (300 x 360) with millimeter consistency."),
            ("100 Real Facial Slices: ", "5 anatomical regions per suspect blended smoothly with 8px NumPy linear alpha feathering."),
            ("Attribute-Driven Labels: ", "40 binary CelebA attributes automatically generate anonymized witness hints (e.g., Eyeglasses, Goatee, Wavy Hair)."),
            ("Ethical Simulation: ", "Public research faces paired with fictional suspect names & case IDs for academic compliance."),
            ("SQLite Integrity: ", "PRAGMA foreign_keys = ON, ON DELETE CASCADE, CHECK constraints, and immutable audit_logs."),
        ],
        font_size=12.0,
    )
    _add_notes(
        s8,
        "Explain how LandmarkAlignedSlicer solves real-world photo variation using CelebA's eye/nose "
        "coordinates and why fictional suspect dossiers keep real-data evaluation ethically responsible."
    )

    # =========================================================================
    # SLIDE 9: INTERACTIVE TKINTER DASHBOARD & LIVE DEMO FLOW
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s9,
        "Interactive Forensic Dashboard & Live System Demo",
        "Role-adaptive Tkinter desktop GUI uniting real-time reconstruction, slicing, analytics, and audits",
        "LIVE DEMO",
        9,
        total_slides,
    )

    tabs_data = [
        (Inches(0.5), Inches(1.45), BLUE_PRIMARY, "Tab 1: Reconstruction & Matching Canvas",
         "• Prev/Next & dropdown selectors for all 5 facial slices\n• Live seam-blended composite portrait preview\n• Runtime Matcher & Slicer switching\n• Ranked match table + side-by-side dossier\n• One-click CSV / JSON / TXT report export"),
        (Inches(6.8), Inches(1.45), TEAL_ACCENT, "Tab 2: Suspect Records & Slicer Inspector",
         "• Full-text search across criminal dossiers\n• Visual 5-strip facial segmentation inspector\n• Enroll new suspects (photo upload or synthetic)\n• Automatic 5-band slicing & SQLite indexing\n• CaseStatus transition controls with integrity guards"),
        (Inches(0.5), Inches(4.02), PURPLE_ACCENT, "Tab 3: Similarity Matrix & Analytics",
         "• Live KPI strip (Suspects, Slices, Top Score, Margin)\n• Embedded Matplotlib horizontal ranking bar chart\n• 2D Regional Similarity Matrix Heatmap (Pandas)\n• Dynamic refresh after every composite match"),
        (Inches(6.8), Inches(4.02), NAVY_DARK, "Tab 4: Admin RBAC & Live Demo Accounts",
         "• Polymorphic user roster & account creation\n• Live timestamped SQLite security audit trail\n• Demo Logins (Quick-Click on Login Screen):\n   Admin: admin / admin123  |  Operator: operator / oper123\n   Witness (Shielded): witness / witn123"),
    ]
    for lx, ty, col, title, body in tabs_data:
        _add_card(s9, lx, ty, Inches(6.02), Inches(2.35), title, col)
        _add_textbox(s9, lx + Inches(0.18), ty + Inches(0.56), Inches(5.68), Inches(1.7), body, font_size=12.0, color=TEXT_BODY)

    _add_rect(s9, Inches(0.5), Inches(6.50), Inches(12.32), Inches(0.45), RGBColor(0xDB, 0xEA, 0xFE), border_color=BLUE_ACCENT)
    _add_textbox(
        s9, Inches(0.65), Inches(6.55), Inches(12.0), Inches(0.35),
        "Live Demo Commands:   python main.py   (GUI Dashboard)     |     python main.py --demo   (OOP Milestones CLI)     |     python -m pytest -v",
        font_size=12, bold=True, color=BLUE_PRIMARY, align=PP_ALIGN.CENTER
    )
    _add_notes(
        s9,
        "Switch now to the live Tkinter app (`python main.py`): 1) Show Witness restricted 1-tab "
        "anonymized canvas; 2) Switch to Operator, align real CelebA slices, run match (99.53%), "
        "show Matplotlib heatmap in Tab 3, and trigger an illegal CaseStatus transition in Tab 2."
    )

    # =========================================================================
    # SLIDE 10: MILESTONE 5 - TESTING, DATA INTEGRITY & EVALUATION RESULTS
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s10,
        "Milestone 5: Testing, Data Integrity & Real-Data Evaluation",
        "Benchmarked on 20 real CelebA portraits (100 slices) & verified with 15 automated Pytest tests",
        "OOP MILESTONE 5",
        10,
        total_slides,
    )

    eval_img = os.path.join(diagrams_dir, "evaluation_results.png")
    if os.path.isfile(eval_img):
        s10.shapes.add_picture(eval_img, Inches(0.45), Inches(1.42), width=Inches(8.35))

    _add_card(s10, Inches(8.98), Inches(1.42), Inches(3.9), Inches(5.4), "Key Metrics & Quality Gates", TEAL_ACCENT)
    _add_bullets(
        s10, Inches(9.12), Inches(1.98), Inches(3.62), Inches(4.7),
        [
            ("Hybrid Exact Recall: ", "99.53% accuracy for CRM-001 vs #2 at 48.30% (+51.23% margin)."),
            ("Partial 4/5 Recall: ", "Rank #1 retrieved across all 3 matchers (90.0% to 92.8%)."),
            ("Partial 3/5 Recall: ", "Still ranks true suspect #1 (75.9% to 80.5%)."),
            ("Pytest Verification: ", "15 / 15 automated tests PASS (encapsulation, polymorphism, matching, DB, RBAC)."),
            ("State Machine Guards: ", "Blocks OPEN -> ARCHIVED and low-confidence IDENTIFIED."),
            ("Code Standard Check: ", "AST scanner verifies 0 f-strings across all modules."),
        ],
        font_size=11.8,
    )
    _add_notes(
        s10,
        "Highlight the +51.23% separation margin on real human CelebA photos — proving the weighted "
        "regional scoring matrix discriminates true suspects cleanly even against 19 other real faces."
    )

    # =========================================================================
    # SLIDE 11: CONCLUSION, FUTURE WORK & Q&A
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    _add_header_and_footer(
        s11,
        "Conclusion, Future Work & Questions",
        "Complete fulfillment of proposal scope, CSC8101 rubrics, and OOP Milestones 1-5",
        "CONCLUSION & Q&A",
        11,
        total_slides,
    )

    _add_card(s11, Inches(0.5), Inches(1.48), Inches(6.0), Inches(3.85), "Summary of Achievements", BLUE_PRIMARY)
    _add_bullets(
        s11, Inches(0.68), Inches(2.05), Inches(5.65), Inches(3.15),
        [
            ("Full OOP Mastery: ", "Encapsulation, ABC abstraction, 4 shallow inheritance hierarchies, composition over inheritance, and polymorphism."),
            ("Production-Grade Features: ", "5-band landmark facial slicing, live interactive canvas, Pandas similarity matrices, RBAC, and SQLite audit logs."),
            ("Verified Real-World Accuracy: ", "99.53% exact recall on real CelebA human portraits and 15/15 green automated Pytest checks."),
        ],
        font_size=13.0,
    )

    _add_card(s11, Inches(6.82), Inches(1.48), Inches(6.0), Inches(3.85), "Future Polymorphic Extensions", PURPLE_ACCENT)
    _add_bullets(
        s11, Inches(7.0), Inches(2.05), Inches(5.65), Inches(3.15),
        [
            ("DeepEmbeddingMatcher(BaseMatcher): ", "Drop-in CNN/ArcFace embedding strategy for cross-pose and age-invariant matching."),
            ("AutoLandmarkDetector: ", "Automatic eye/nose detection for unconstrained field CCTV captures prior to slicing."),
            ("Multi-Station PostgreSQL Backend: ", "Swap SQLite for distributed law-enforcement deployments behind DatabaseManager."),
        ],
        font_size=13.0,
    )

    # Bottom Q&A banner
    _add_rect(s11, Inches(0.5), Inches(5.58), Inches(12.32), Inches(1.22), NAVY_DARK, border_color=TEAL_ACCENT)
    _add_textbox(
        s11, Inches(0.75), Inches(5.68), Inches(11.8), Inches(0.52),
        "Thank You!  Questions & Live Defense",
        font_size=22, bold=True, color=WHITE, align=PP_ALIGN.CENTER
    )
    _add_textbox(
        s11, Inches(0.75), Inches(6.22), Inches(11.8), Inches(0.42),
        "Kisomose Tonny (MSc. Computer Science)  |  Repository: https://github.com/kisomose/criminal-face-identification-system",
        font_size=12.5, color=SKY_LIGHT, align=PP_ALIGN.CENTER
    )
    _add_notes(
        s11,
        "Thank the panel and invite questions on UML design, inheritance risk mitigation, "
        "polymorphism, data integrity, or real CelebA matching accuracy."
    )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    prs.save(output_path)
    print("Generated PowerPoint presentation: {0}".format(output_path))


def main():
    out_file = os.path.join(PROJECT_ROOT, "docs", "CFIS_Project_Presentation.pptx")
    build_presentation(out_file)


if __name__ == "__main__":
    main()
