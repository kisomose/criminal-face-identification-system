"""
Interactive Forensic Dashboard GUI for the Criminal Face Identification System.

Built with Tkinter, Pillow (ImageTk), Pandas, and Matplotlib.
Dynamically adapts available tabs and dossier visibility using polymorphic
User methods (get_dashboard_tabs(), can_perform(), describe_role()).
"""

import os
import random
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from PIL import Image, ImageTk

from cfis.exceptions import CFISException
from cfis.matching.matcher import SimilarityMatrixAnalyzer
from cfis.models.enums import ActionPermission, CaseStatus, FacialRegion, RiskLevel
from cfis.models.user import Administrator, Operator, Witness
from cfis.processing.synthetic_faces import SyntheticPortraitGenerator
from cfis.services.exporters import (
    CSVReportExporter,
    JSONReportExporter,
    TextSummaryExporter,
)


class CFISDashboardApp:
    """Main Tkinter desktop application for CFIS."""

    BG_DARK = "#0F172A"
    BG_CARD = "#1E293B"
    BG_LIGHT = "#F1F5F9"
    BG_WHITE = "#FFFFFF"
    ACCENT = "#2563EB"
    ACCENT_SUCCESS = "#059669"
    ACCENT_WARN = "#D97706"
    ACCENT_DANGER = "#DC2626"
    TEXT_DARK = "#0F172A"
    TEXT_MUTED = "#475569"

    def __init__(self, engine):
        self._engine = engine
        self._current_user = None
        self._slice_catalog = {}
        self._slice_indices = {}
        self._region_combos = {}
        self._latest_matches = []
        self._latest_matrix_df = None
        self._latest_composite = None
        self._photo_refs = []

        self._root = tk.Tk()
        self._root.title(
            "Criminal Face Identification System (CFIS) - OOP Forensic Suite"
        )
        self._root.geometry("1340x820")
        self._root.minsize(1120, 720)
        self._root.configure(bg=self.BG_LIGHT)

        self._configure_styles()
        self._container = tk.Frame(self._root, bg=self.BG_LIGHT)
        self._container.pack(fill=tk.BOTH, expand=True)

        self._show_login_screen()

    def _configure_styles(self):
        style = ttk.Style(self._root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TNotebook", background=self.BG_LIGHT, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 8),
        )
        style.configure(
            "Treeview",
            font=("Segoe UI", 9),
            rowheight=26,
            background=self.BG_WHITE,
            fieldbackground=self.BG_WHITE,
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
            background="#E2E8F0",
            foreground=self.TEXT_DARK,
        )

    def _clear_container(self):
        for widget in self._container.winfo_children():
            widget.destroy()
        self._photo_refs = []

    # =========================================================================
    # LOGIN SCREEN
    # =========================================================================

    def _show_login_screen(self):
        self._clear_container()
        self._current_user = None

        outer = tk.Frame(self._container, bg=self.BG_DARK)
        outer.pack(fill=tk.BOTH, expand=True)

        card = tk.Frame(
            outer,
            bg=self.BG_WHITE,
            padx=36,
            pady=32,
            highlightbackground="#334155",
            highlightthickness=2,
        )
        card.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=480)

        tk.Label(
            card,
            text="CRIMINAL FACE IDENTIFICATION SYSTEM",
            font=("Segoe UI", 14, "bold"),
            fg=self.BG_DARK,
            bg=self.BG_WHITE,
        ).pack(pady=(0, 4))

        tk.Label(
            card,
            text="Object-Oriented Forensic Reconstruction & Record Matching",
            font=("Segoe UI", 9),
            fg=self.TEXT_MUTED,
            bg=self.BG_WHITE,
        ).pack(pady=(0, 20))

        tk.Label(
            card,
            text="Username",
            font=("Segoe UI", 10, "bold"),
            fg=self.TEXT_DARK,
            bg=self.BG_WHITE,
            anchor="w",
        ).pack(fill=tk.X)
        self._login_user_var = tk.StringVar(value="admin")
        user_entry = ttk.Entry(
            card, textvariable=self._login_user_var, font=("Segoe UI", 10)
        )
        user_entry.pack(fill=tk.X, pady=(4, 12))

        tk.Label(
            card,
            text="Password",
            font=("Segoe UI", 10, "bold"),
            fg=self.TEXT_DARK,
            bg=self.BG_WHITE,
            anchor="w",
        ).pack(fill=tk.X)
        self._login_pass_var = tk.StringVar(value="admin123")
        pass_entry = ttk.Entry(
            card, textvariable=self._login_pass_var, show="*", font=("Segoe UI", 10)
        )
        pass_entry.pack(fill=tk.X, pady=(4, 16))
        pass_entry.bind("<Return>", lambda _evt: self._handle_login())

        tk.Button(
            card,
            text="Sign In to Forensic Dashboard",
            font=("Segoe UI", 10, "bold"),
            bg=self.ACCENT,
            fg="white",
            activebackground="#1D4ED8",
            activeforeground="white",
            relief=tk.FLAT,
            pady=9,
            cursor="hand2",
            command=self._handle_login,
        ).pack(fill=tk.X, pady=(0, 18))

        tk.Label(
            card,
            text="Quick Demo Role Switch (RBAC Polymorphism):",
            font=("Segoe UI", 9, "bold"),
            fg=self.TEXT_MUTED,
            bg=self.BG_WHITE,
        ).pack(pady=(0, 8))

        quick_frame = tk.Frame(card, bg=self.BG_WHITE)
        quick_frame.pack(fill=tk.X)

        roles_demo = [
            ("Administrator", "admin", "admin123", "#1E40AF"),
            ("Operator", "operator", "oper123", "#047857"),
            ("Witness", "witness", "witn123", "#B45309"),
        ]
        for label, uname, pwd, color in roles_demo:
            tk.Button(
                quick_frame,
                text=label,
                font=("Segoe UI", 9, "bold"),
                bg=color,
                fg="white",
                relief=tk.FLAT,
                pady=6,
                cursor="hand2",
                command=lambda u=uname, p=pwd: self._quick_login(u, p),
            ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=3)

        tk.Label(
            card,
            text="Uganda Christian University | CSC8101 OOP Project - Kisomose Tonny",
            font=("Segoe UI", 8),
            fg="#64748B",
            bg=self.BG_WHITE,
        ).pack(pady=(18, 0))

    def _quick_login(self, username, password):
        self._login_user_var.set(username)
        self._login_pass_var.set(password)
        self._handle_login()

    def _handle_login(self):
        username = self._login_user_var.get().strip()
        password = self._login_pass_var.get()
        try:
            user = self._engine.authenticate(username, password)
            self._current_user = user
            self._build_main_dashboard()
        except CFISException as exc:
            messagebox.showerror("Authentication Failed", str(exc))

    # =========================================================================
    # MAIN DASHBOARD SHELL
    # =========================================================================

    def _build_main_dashboard(self):
        self._clear_container()
        self._slice_catalog = self._engine.get_slice_catalog()

        # Header Bar
        header = tk.Frame(self._container, bg=self.BG_DARK, height=62, padx=18)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        left_hdr = tk.Frame(header, bg=self.BG_DARK)
        left_hdr.pack(side=tk.LEFT, fill=tk.Y, pady=8)

        tk.Label(
            left_hdr,
            text="CFIS | Criminal Face Identification System",
            font=("Segoe UI", 13, "bold"),
            fg="white",
            bg=self.BG_DARK,
        ).pack(anchor="w")

        tk.Label(
            left_hdr,
            text=self._current_user.describe_role(),
            font=("Segoe UI", 8),
            fg="#94A3B8",
            bg=self.BG_DARK,
        ).pack(anchor="w")

        right_hdr = tk.Frame(header, bg=self.BG_DARK)
        right_hdr.pack(side=tk.RIGHT, pady=12)

        role_badge = tk.Label(
            right_hdr,
            text="ROLE: {0}".format(self._current_user.get_role().upper()),
            font=("Segoe UI", 9, "bold"),
            bg="#1E293B",
            fg="#38BDF8",
            padx=10,
            pady=4,
        )
        role_badge.pack(side=tk.LEFT, padx=(0, 10))

        tk.Button(
            right_hdr,
            text="Switch User / Logout",
            font=("Segoe UI", 9, "bold"),
            bg=self.ACCENT_DANGER,
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._show_login_screen,
        ).pack(side=tk.LEFT)

        # Notebook Tabs dynamically provisioned by User.get_dashboard_tabs()
        self._notebook = ttk.Notebook(self._container)
        self._notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        allowed_tabs = self._current_user.get_dashboard_tabs()

        if "reconstruction" in allowed_tabs:
            recon_tab = tk.Frame(self._notebook, bg=self.BG_LIGHT)
            self._notebook.add(recon_tab, text="  1. Reconstruction & Matching Canvas  ")
            self._build_reconstruction_tab(recon_tab)

        if "records" in allowed_tabs:
            records_tab = tk.Frame(self._notebook, bg=self.BG_LIGHT)
            self._notebook.add(records_tab, text="  2. Suspect Records & Facial Slicer  ")
            self._build_records_tab(records_tab)

        if "analytics" in allowed_tabs:
            analytics_tab = tk.Frame(self._notebook, bg=self.BG_LIGHT)
            self._notebook.add(analytics_tab, text="  3. Similarity Matrix & Analytics  ")
            self._build_analytics_tab(analytics_tab)

        if "admin" in allowed_tabs:
            admin_tab = tk.Frame(self._notebook, bg=self.BG_LIGHT)
            self._notebook.add(admin_tab, text="  4. User Management & Audit Log  ")
            self._build_admin_tab(admin_tab)

        # Status Footer
        self._status_var = tk.StringVar(
            value="Ready. Signed in as {0} ({1}). Select facial slices and run match.".format(
                self._current_user.full_name, self._current_user.get_role()
            )
        )
        status_bar = tk.Label(
            self._container,
            textvariable=self._status_var,
            font=("Segoe UI", 9),
            bg="#E2E8F0",
            fg=self.TEXT_DARK,
            anchor="w",
            padx=12,
            pady=4,
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    # =========================================================================
    # TAB 1: INTERACTIVE RECONSTRUCTION & MATCHING CANVAS
    # =========================================================================

    def _build_reconstruction_tab(self, parent):
        # Three-column layout: Feature Selectors | Live Composite Canvas | Match Results
        left_col = tk.Frame(parent, bg=self.BG_WHITE, padx=14, pady=14, width=340)
        left_col.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_col.pack_propagate(False)

        center_col = tk.Frame(parent, bg=self.BG_WHITE, padx=14, pady=14, width=360)
        center_col.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        center_col.pack_propagate(False)

        right_col = tk.Frame(parent, bg=self.BG_WHITE, padx=14, pady=14)
        right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # ---- Left Column: Facial Feature Slice Selectors ----
        tk.Label(
            left_col,
            text="Eyewitness Facial Feature Selector",
            font=("Segoe UI", 11, "bold"),
            fg=self.TEXT_DARK,
            bg=self.BG_WHITE,
        ).pack(anchor="w", pady=(0, 4))

        tk.Label(
            left_col,
            text="Choose anonymized slices matching the suspect:",
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.BG_WHITE,
        ).pack(anchor="w", pady=(0, 10))

        self._slice_indices = {}
        self._region_combos = {}

        for region in FacialRegion.ordered_regions():
            slices = self._slice_catalog.get(region, [])
            self._slice_indices[region] = 0

            box = tk.LabelFrame(
                left_col,
                text=" {0} ".format(region.display_label()),
                font=("Segoe UI", 9, "bold"),
                fg=self.TEXT_DARK,
                bg=self.BG_WHITE,
                padx=8,
                pady=6,
            )
            box.pack(fill=tk.X, pady=5)

            labels = [s.feature_label for s in slices]
            combo = ttk.Combobox(
                box, values=labels, state="readonly", font=("Segoe UI", 9)
            )
            if labels:
                combo.current(0)
            combo.pack(fill=tk.X, pady=(0, 6))
            combo.bind(
                "<<ComboboxSelected>>",
                lambda _evt, r=region, c=combo: self._on_combo_select(r, c),
            )
            self._region_combos[region] = combo

            nav_row = tk.Frame(box, bg=self.BG_WHITE)
            nav_row.pack(fill=tk.X)
            tk.Button(
                nav_row,
                text="< Prev",
                font=("Segoe UI", 8, "bold"),
                bg="#E2E8F0",
                relief=tk.FLAT,
                padx=8,
                pady=3,
                command=lambda r=region: self._step_slice(r, -1),
            ).pack(side=tk.LEFT)
            tk.Button(
                nav_row,
                text="Next >",
                font=("Segoe UI", 8, "bold"),
                bg="#E2E8F0",
                relief=tk.FLAT,
                padx=8,
                pady=3,
                command=lambda r=region: self._step_slice(r, 1),
            ).pack(side=tk.RIGHT)

        # Quick utility controls
        util_frame = tk.Frame(left_col, bg=self.BG_WHITE)
        util_frame.pack(fill=tk.X, pady=(12, 0))

        tk.Button(
            util_frame,
            text="Randomize Mix",
            font=("Segoe UI", 9, "bold"),
            bg="#475569",
            fg="white",
            relief=tk.FLAT,
            pady=6,
            cursor="hand2",
            command=self._randomize_composite,
        ).pack(fill=tk.X, pady=(0, 6))

        if self._current_user.can_perform(ActionPermission.VIEW_CRIMINAL_RECORDS):
            tk.Button(
                util_frame,
                text="Align All Slices to Top Suspect Preset",
                font=("Segoe UI", 8, "bold"),
                bg="#0F766E",
                fg="white",
                relief=tk.FLAT,
                pady=6,
                cursor="hand2",
                command=self._align_preset_suspect,
            ).pack(fill=tk.X)

        # ---- Center Column: Live Composite Canvas & Algorithm Controls ----
        tk.Label(
            center_col,
            text="Live Reconstructed Suspect Canvas",
            font=("Segoe UI", 11, "bold"),
            fg=self.TEXT_DARK,
            bg=self.BG_WHITE,
        ).pack(anchor="w", pady=(0, 8))

        self._composite_canvas_label = tk.Label(
            center_col,
            bg="#CBD5E1",
            width=300,
            height=360,
            relief=tk.SOLID,
            bd=1,
        )
        self._composite_canvas_label.pack(pady=(0, 12))

        tk.Label(
            center_col,
            text="Case Reference:",
            font=("Segoe UI", 9, "bold"),
            bg=self.BG_WHITE,
        ).pack(anchor="w")
        self._case_ref_var = tk.StringVar(value="CASE-2026-014")
        ttk.Entry(
            center_col, textvariable=self._case_ref_var, font=("Segoe UI", 9)
        ).pack(fill=tk.X, pady=(2, 8))

        tk.Label(
            center_col,
            text="Image Merging Processor (Polymorphic):",
            font=("Segoe UI", 9, "bold"),
            bg=self.BG_WHITE,
        ).pack(anchor="w")
        default_proc = (
            "landmark_aligned"
            if self._engine.image_processor.__class__.__name__ == "LandmarkAlignedSlicer"
            else "enhanced"
        )
        self._processor_var = tk.StringVar(value=default_proc)
        proc_combo = ttk.Combobox(
            center_col,
            textvariable=self._processor_var,
            values=["landmark_aligned", "enhanced", "proportional"],
            state="readonly",
            font=("Segoe UI", 9),
        )
        proc_combo.pack(fill=tk.X, pady=(2, 8))
        proc_combo.bind("<<ComboboxSelected>>", lambda _evt: self._update_live_preview())

        tk.Label(
            center_col,
            text="Matching Algorithm Strategy (Polymorphic):",
            font=("Segoe UI", 9, "bold"),
            bg=self.BG_WHITE,
        ).pack(anchor="w")
        self._matcher_var = tk.StringVar(value="hybrid")
        ttk.Combobox(
            center_col,
            textvariable=self._matcher_var,
            values=["hybrid", "slice_feature", "pixel_histogram"],
            state="readonly",
            font=("Segoe UI", 9),
        ).pack(fill=tk.X, pady=(2, 12))

        tk.Button(
            center_col,
            text="RUN FACIAL MATCH & PREDICT",
            font=("Segoe UI", 10, "bold"),
            bg=self.ACCENT_SUCCESS,
            fg="white",
            activebackground="#047857",
            activeforeground="white",
            relief=tk.FLAT,
            pady=10,
            cursor="hand2",
            command=self._run_matching_workflow,
        ).pack(fill=tk.X)

        # ---- Right Column: Ranked Match Predictions & Comparison ----
        tk.Label(
            right_col,
            text="Algorithmic Match Predictions & Similarity Scores",
            font=("Segoe UI", 11, "bold"),
            fg=self.TEXT_DARK,
            bg=self.BG_WHITE,
        ).pack(anchor="w", pady=(0, 6))

        columns = ("rank", "id", "suspect", "score", "tier", "eyes", "nose", "lips")
        self._match_tree = ttk.Treeview(
            right_col, columns=columns, show="headings", height=9
        )
        headings = {
            "rank": ("#", 32),
            "id": ("Record ID", 80),
            "suspect": ("Suspect Name", 130),
            "score": ("Match %", 70),
            "tier": ("Confidence Tier", 115),
            "eyes": ("Eyes %", 58),
            "nose": ("Nose %", 58),
            "lips": ("Lips %", 58),
        }
        for col_key, (col_title, col_w) in headings.items():
            self._match_tree.heading(col_key, text=col_title)
            self._match_tree.column(col_key, width=col_w, anchor=tk.CENTER)
        self._match_tree.pack(fill=tk.X, pady=(0, 10))
        self._match_tree.bind("<<TreeviewSelect>>", self._on_match_row_selected)

        # Matched Suspect Comparison Panel
        compare_frame = tk.LabelFrame(
            right_col,
            text=" Top Matched Suspect Dossier ",
            font=("Segoe UI", 9, "bold"),
            bg=self.BG_WHITE,
            padx=10,
            pady=8,
        )
        compare_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self._matched_photo_label = tk.Label(
            compare_frame,
            text="Run match\nto preview",
            bg="#E2E8F0",
            fg=self.TEXT_MUTED,
            width=18,
            height=10,
        )
        self._matched_photo_label.pack(side=tk.LEFT, padx=(0, 12))

        self._matched_details_text = tk.Text(
            compare_frame,
            height=10,
            font=("Segoe UI", 9),
            bg="#F8FAFC",
            relief=tk.FLAT,
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self._matched_details_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Export Bar (Operators & Admins)
        if self._current_user.can_perform(ActionPermission.EXPORT_REPORTS):
            exp_bar = tk.Frame(right_col, bg=self.BG_WHITE)
            exp_bar.pack(fill=tk.X)
            tk.Label(
                exp_bar,
                text="Export Forensic Report:",
                font=("Segoe UI", 9, "bold"),
                bg=self.BG_WHITE,
            ).pack(side=tk.LEFT, padx=(0, 8))

            for label, exporter_cls in (
                ("CSV Matrix", CSVReportExporter),
                ("JSON Report", JSONReportExporter),
                ("TXT Briefing", TextSummaryExporter),
            ):
                tk.Button(
                    exp_bar,
                    text=label,
                    font=("Segoe UI", 8, "bold"),
                    bg=self.ACCENT,
                    fg="white",
                    relief=tk.FLAT,
                    padx=10,
                    pady=5,
                    cursor="hand2",
                    command=lambda cls=exporter_cls: self._export_results(cls()),
                ).pack(side=tk.LEFT, padx=4)

        self._update_live_preview()

    def _on_combo_select(self, region, combo):
        idx = combo.current()
        if idx >= 0:
            self._slice_indices[region] = idx
            self._update_live_preview()

    def _step_slice(self, region, delta):
        slices = self._slice_catalog.get(region, [])
        if not slices:
            return
        new_idx = (self._slice_indices.get(region, 0) + delta) % len(slices)
        self._slice_indices[region] = new_idx
        self._region_combos[region].current(new_idx)
        self._update_live_preview()

    def _randomize_composite(self):
        for region in FacialRegion.ordered_regions():
            slices = self._slice_catalog.get(region, [])
            if slices:
                rand_idx = random.randint(0, len(slices) - 1)
                self._slice_indices[region] = rand_idx
                self._region_combos[region].current(rand_idx)
        self._update_live_preview()

    def _align_preset_suspect(self):
        """Align all 5 regions to the same suspect index (cycles through suspects)."""
        first_region = FacialRegion.HAIR_FOREHEAD
        total = len(self._slice_catalog.get(first_region, []))
        if total == 0:
            return
        next_idx = (self._slice_indices.get(first_region, 0) + 1) % total
        for region in FacialRegion.ordered_regions():
            slices = self._slice_catalog.get(region, [])
            if next_idx < len(slices):
                self._slice_indices[region] = next_idx
                self._region_combos[region].current(next_idx)
        self._update_live_preview()

    def _get_selected_slices_dict(self):
        selected = {}
        for region in FacialRegion.ordered_regions():
            slices = self._slice_catalog.get(region, [])
            idx = self._slice_indices.get(region, 0)
            if slices and 0 <= idx < len(slices):
                selected[region] = slices[idx]
        return selected

    def _update_live_preview(self):
        selected = self._get_selected_slices_dict()
        if not selected:
            return
        try:
            self._engine.set_image_processor(self._processor_var.get())
            merged = self._engine.image_processor.merge_slices(selected, output_path=None)
            tk_img = ImageTk.PhotoImage(merged)
            self._composite_canvas_label.configure(image=tk_img, text="")
            self._composite_canvas_label.image = tk_img
        except CFISException as exc:
            self._status_var.set("Preview error: {0}".format(exc))

    def _run_matching_workflow(self):
        selected = self._get_selected_slices_dict()
        if not selected:
            messagebox.showwarning("No Slices", "Please select at least one facial slice.")
            return
        try:
            self._engine.set_image_processor(self._processor_var.get())
            composite, merged_img, results, matrix_df = (
                self._engine.build_and_match_composite(
                    acting_user=self._current_user,
                    selected_slices=selected,
                    case_reference=self._case_ref_var.get().strip() or "CASE-2026-014",
                    matcher_key=self._matcher_var.get(),
                )
            )
            self._latest_composite = composite
            self._latest_matches = results
            self._latest_matrix_df = matrix_df

            tk_img = ImageTk.PhotoImage(merged_img)
            self._composite_canvas_label.configure(image=tk_img)
            self._composite_canvas_label.image = tk_img

            # Populate match tree
            for item in self._match_tree.get_children():
                self._match_tree.delete(item)

            can_view_dossier = self._current_user.can_perform(
                ActionPermission.VIEW_CRIMINAL_RECORDS
            )
            for idx, res in enumerate(results, start=1):
                display_id = res.criminal_id if can_view_dossier else "CONFIDENTIAL"
                display_name = (
                    res.suspect_name
                    if can_view_dossier
                    else "Candidate #{0} (Operator Review)".format(idx)
                )
                r_scores = res.region_scores
                self._match_tree.insert(
                    "",
                    tk.END,
                    iid=res.criminal_id,
                    values=(
                        idx,
                        display_id,
                        display_name,
                        "{0:.2f}%".format(res.overall_score),
                        res.confidence_tier.value,
                        "{0:.1f}".format(r_scores.get(FacialRegion.EYES_EYEBROWS, 0.0)),
                        "{0:.1f}".format(r_scores.get(FacialRegion.NOSE, 0.0)),
                        "{0:.1f}".format(r_scores.get(FacialRegion.LIPS_MOUTH, 0.0)),
                    ),
                )

            if results:
                self._match_tree.selection_set(results[0].criminal_id)
                self._display_matched_suspect(results[0])
                self._status_var.set(
                    "Match completed ({0}). Top similarity: {1:.2f}% [{2}].".format(
                        self._engine.matcher.get_algorithm_name(),
                        results[0].overall_score,
                        results[0].confidence_tier.value,
                    )
                )

            if hasattr(self, "_analytics_canvas_host"):
                self._refresh_analytics_charts()
            if hasattr(self, "_audit_tree"):
                self._refresh_admin_views()

        except CFISException as exc:
            messagebox.showerror("Matching Error", str(exc))

    def _on_match_row_selected(self, _evt):
        sel = self._match_tree.selection()
        if not sel:
            return
        cid = sel[0]
        for res in self._latest_matches:
            if res.criminal_id == cid:
                self._display_matched_suspect(res)
                break

    def _display_matched_suspect(self, match_result):
        can_view = self._current_user.can_perform(ActionPermission.VIEW_CRIMINAL_RECORDS)
        self._matched_details_text.configure(state=tk.NORMAL)
        self._matched_details_text.delete("1.0", tk.END)

        if not can_view:
            self._matched_photo_label.configure(
                image="",
                text="Restricted\n(Witness Mode)",
                width=18,
                height=10,
            )
            msg = (
                "WITNESS PRIVACY SHIELD ACTIVE\n\n"
                "Composite ID : {0}\n"
                "Match Score  : {1:.2f}% ({2})\n"
                "Matcher Used : {3}\n\n"
                "For investigative integrity, suspect personal dossiers and "
                "mugshots are visible only to authorized Forensic Operators "
                "and Administrators. Your composite has been logged for review."
            ).format(
                self._latest_composite.composite_id if self._latest_composite else "N/A",
                match_result.overall_score,
                match_result.confidence_tier.value,
                match_result.matcher_name,
            )
            self._matched_details_text.insert(tk.END, msg)
            self._matched_details_text.configure(state=tk.DISABLED)
            return

        try:
            record = self._engine.db.get_criminal_record(match_result.criminal_id)
            if record.portrait_path and os.path.isfile(record.portrait_path):
                with Image.open(record.portrait_path) as img:
                    thumb = img.convert("RGB").resize((150, 180), Image.Resampling.LANCZOS)
                tk_thumb = ImageTk.PhotoImage(thumb)
                self._matched_photo_label.configure(
                    image=tk_thumb, text="", width=150, height=180
                )
                self._matched_photo_label.image = tk_thumb

            r_scores = match_result.region_scores
            dossier = (
                "Suspect Name  : {0} (Alias: {1})\n"
                "Criminal ID   : {2}  |  Age: {3}  |  Gender: {4}\n"
                "Crime Category: {5}\n"
                "Risk Level    : {6}  |  Case Status: {7}\n"
                "Overall Match : {8:.2f}% ({9})\n"
                "Region Scores : Hair {10:.1f}% | Eyes {11:.1f}% | Nose {12:.1f}% | Lips {13:.1f}% | Jaw {14:.1f}%\n"
                "Case Notes    : {15}"
            ).format(
                record.full_name,
                record.alias,
                record.criminal_id,
                record.age,
                record.gender,
                record.crime_category,
                record.risk_level.value,
                record.case_status.value,
                match_result.overall_score,
                match_result.confidence_tier.value,
                r_scores.get(FacialRegion.HAIR_FOREHEAD, 0.0),
                r_scores.get(FacialRegion.EYES_EYEBROWS, 0.0),
                r_scores.get(FacialRegion.NOSE, 0.0),
                r_scores.get(FacialRegion.LIPS_MOUTH, 0.0),
                r_scores.get(FacialRegion.JAW_CHIN, 0.0),
                record.notes,
            )
            self._matched_details_text.insert(tk.END, dossier)
        except CFISException as exc:
            self._matched_details_text.insert(tk.END, "Error: {0}".format(exc))
        self._matched_details_text.configure(state=tk.DISABLED)

    def _export_results(self, exporter):
        if not self._latest_matches:
            messagebox.showinfo(
                "No Results", "Run a facial match first before exporting."
            )
            return
        ext = exporter.get_file_extension()
        default_name = "cfis_match_report{0}".format(ext)
        save_path = filedialog.asksaveasfilename(
            initialdir=self._engine.exports_dir,
            initialfile=default_name,
            defaultextension=ext,
            filetypes=[(exporter.get_format_name(), "*{0}".format(ext))],
        )
        if not save_path:
            return
        try:
            saved = self._engine.export_match_report(
                acting_user=self._current_user,
                exporter=exporter,
                match_results=self._latest_matches,
                output_path=save_path,
                case_reference=self._case_ref_var.get().strip() or "CASE-2026-014",
            )
            messagebox.showinfo(
                "Export Successful",
                "Report exported ({0}):\n{1}".format(exporter.get_format_name(), saved),
            )
            if hasattr(self, "_audit_tree"):
                self._refresh_admin_views()
        except CFISException as exc:
            messagebox.showerror("Export Failed", str(exc))

    # =========================================================================
    # TAB 2: SUSPECT RECORDS & FACIAL SLICER
    # =========================================================================

    def _build_records_tab(self, parent):
        top_bar = tk.Frame(parent, bg=self.BG_WHITE, padx=12, pady=10)
        top_bar.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            top_bar,
            text="Search Suspects:",
            font=("Segoe UI", 9, "bold"),
            bg=self.BG_WHITE,
        ).pack(side=tk.LEFT, padx=(0, 6))

        self._search_var = tk.StringVar()
        search_entry = ttk.Entry(
            top_bar, textvariable=self._search_var, width=28, font=("Segoe UI", 9)
        )
        search_entry.pack(side=tk.LEFT, padx=(0, 6))
        search_entry.bind("<Return>", lambda _evt: self._refresh_records_table())

        tk.Button(
            top_bar,
            text="Search",
            font=("Segoe UI", 9, "bold"),
            bg=self.ACCENT,
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=4,
            command=self._refresh_records_table,
        ).pack(side=tk.LEFT, padx=(0, 12))

        tk.Button(
            top_bar,
            text="+ Enroll New Suspect & Auto-Slice Portrait",
            font=("Segoe UI", 9, "bold"),
            bg=self.ACCENT_SUCCESS,
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._open_enroll_dialog,
        ).pack(side=tk.RIGHT)

        body = tk.Frame(parent, bg=self.BG_LIGHT)
        body.pack(fill=tk.BOTH, expand=True)

        left_tbl = tk.Frame(body, bg=self.BG_WHITE, padx=10, pady=10)
        left_tbl.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        cols = ("id", "name", "alias", "age", "crime", "risk", "status", "slices")
        self._records_tree = ttk.Treeview(
            left_tbl, columns=cols, show="headings", height=18
        )
        col_defs = {
            "id": ("Criminal ID", 86),
            "name": ("Full Name", 140),
            "alias": ("Alias", 80),
            "age": ("Age", 45),
            "crime": ("Crime Category", 160),
            "risk": ("Risk", 78),
            "status": ("Case Status", 130),
            "slices": ("Slices", 50),
        }
        for k, (title, w) in col_defs.items():
            self._records_tree.heading(k, text=title)
            self._records_tree.column(k, width=w, anchor=tk.CENTER)
        self._records_tree.pack(fill=tk.BOTH, expand=True)
        self._records_tree.bind("<<TreeviewSelect>>", self._on_record_selected)

        # Case Status Transition & Admin Delete Controls
        action_bar = tk.Frame(left_tbl, bg=self.BG_WHITE, pady=8)
        action_bar.pack(fill=tk.X)

        tk.Label(
            action_bar,
            text="Transition Case Status:",
            font=("Segoe UI", 9, "bold"),
            bg=self.BG_WHITE,
        ).pack(side=tk.LEFT, padx=(0, 6))

        self._new_status_var = tk.StringVar(value=CaseStatus.IDENTIFIED.value)
        ttk.Combobox(
            action_bar,
            textvariable=self._new_status_var,
            values=[s.value for s in CaseStatus],
            state="readonly",
            width=22,
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            action_bar,
            text="Apply Status Transition",
            font=("Segoe UI", 9, "bold"),
            bg=self.ACCENT_WARN,
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=4,
            command=self._apply_status_transition,
        ).pack(side=tk.LEFT, padx=(0, 10))

        if self._current_user.can_perform(ActionPermission.DELETE_CRIMINAL):
            tk.Button(
                action_bar,
                text="Delete Selected Record",
                font=("Segoe UI", 9, "bold"),
                bg=self.ACCENT_DANGER,
                fg="white",
                relief=tk.FLAT,
                padx=10,
                pady=4,
                command=self._delete_selected_record,
            ).pack(side=tk.RIGHT)

        # Right preview panel showing full portrait & its 5 sliced anatomical strips
        right_inspect = tk.Frame(body, bg=self.BG_WHITE, padx=12, pady=12, width=380)
        right_inspect.pack(side=tk.LEFT, fill=tk.Y)
        right_inspect.pack_propagate(False)

        tk.Label(
            right_inspect,
            text="Facial Segmentation Inspector (5 Slices)",
            font=("Segoe UI", 10, "bold"),
            fg=self.TEXT_DARK,
            bg=self.BG_WHITE,
        ).pack(anchor="w", pady=(0, 8))

        self._inspector_title = tk.Label(
            right_inspect,
            text="Select a suspect record to inspect slices.",
            font=("Segoe UI", 9),
            fg=self.TEXT_MUTED,
            bg=self.BG_WHITE,
        )
        self._inspector_title.pack(anchor="w", pady=(0, 8))

        self._slice_preview_frame = tk.Frame(right_inspect, bg=self.BG_WHITE)
        self._slice_preview_frame.pack(fill=tk.BOTH, expand=True)

        self._refresh_records_table()

    def _refresh_records_table(self):
        for item in self._records_tree.get_children():
            self._records_tree.delete(item)
        try:
            records = self._engine.get_criminal_records(
                self._current_user, search_query=self._search_var.get()
            )
            for rec in records:
                self._records_tree.insert(
                    "",
                    tk.END,
                    iid=rec.criminal_id,
                    values=(
                        rec.criminal_id,
                        rec.full_name,
                        rec.alias,
                        rec.age,
                        rec.crime_category,
                        rec.risk_level.value,
                        rec.case_status.value,
                        "{0}/5".format(len(rec.get_all_slices())),
                    ),
                )
        except CFISException as exc:
            messagebox.showerror("Error Loading Records", str(exc))

    def _on_record_selected(self, _evt):
        sel = self._records_tree.selection()
        if not sel:
            return
        cid = sel[0]
        try:
            rec = self._engine.db.get_criminal_record(cid)
            self._inspector_title.configure(
                text="{0} - {1} ({2})".format(
                    rec.criminal_id, rec.full_name, rec.crime_category
                )
            )
            for widget in self._slice_preview_frame.winfo_children():
                widget.destroy()

            for region in FacialRegion.ordered_regions():
                slc = rec.get_slice(region)
                row_f = tk.Frame(self._slice_preview_frame, bg="#F8FAFC", pady=3, padx=4)
                row_f.pack(fill=tk.X, pady=3)

                tk.Label(
                    row_f,
                    text=region.display_label(),
                    font=("Segoe UI", 8, "bold"),
                    width=16,
                    anchor="w",
                    bg="#F8FAFC",
                ).pack(side=tk.LEFT)

                if slc and os.path.isfile(slc.image_path):
                    with Image.open(slc.image_path) as img:
                        strip = img.convert("RGB").resize((190, 44), Image.Resampling.LANCZOS)
                    tk_strip = ImageTk.PhotoImage(strip)
                    lbl = tk.Label(row_f, image=tk_strip, bg="#F8FAFC")
                    lbl.image = tk_strip
                    lbl.pack(side=tk.LEFT, padx=4)
        except CFISException as exc:
            messagebox.showerror("Inspector Error", str(exc))

    def _apply_status_transition(self):
        sel = self._records_tree.selection()
        if not sel:
            messagebox.showwarning("Selection Required", "Select a suspect record first.")
            return
        cid = sel[0]
        target = self._new_status_var.get()
        confidence = None
        if target == CaseStatus.IDENTIFIED.value:
            # Check if we have a recent matching score for this suspect
            for res in self._latest_matches:
                if res.criminal_id == cid:
                    confidence = res.overall_score
                    break
            if confidence is None:
                confidence = 95.0
        try:
            updated = self._engine.update_case_status(
                acting_user=self._current_user,
                criminal_id=cid,
                new_status=target,
                match_confidence=confidence,
            )
            self._refresh_records_table()
            self._status_var.set(
                "Updated case {0} status to {1}.".format(
                    updated.criminal_id, updated.case_status.value
                )
            )
        except CFISException as exc:
            messagebox.showerror("State Transition Rejected (Data Integrity)", str(exc))

    def _delete_selected_record(self):
        sel = self._records_tree.selection()
        if not sel:
            messagebox.showwarning("Selection Required", "Select a suspect record first.")
            return
        cid = sel[0]
        if not messagebox.askyesno(
            "Confirm Delete",
            "Delete suspect '{0}' and all 5 composed facial slices?".format(cid),
        ):
            return
        try:
            self._engine.delete_criminal_record(self._current_user, cid)
            self._slice_catalog = self._engine.get_slice_catalog()
            self._refresh_records_table()
            self._status_var.set("Deleted criminal record {0}.".format(cid))
        except CFISException as exc:
            messagebox.showerror("Delete Failed", str(exc))

    def _open_enroll_dialog(self):
        dlg = tk.Toplevel(self._root)
        dlg.title("Enroll New Suspect & Auto-Slice Portrait")
        dlg.geometry("460x520")
        dlg.configure(bg=self.BG_WHITE)
        dlg.transient(self._root)
        dlg.grab_set()

        frame = tk.Frame(dlg, bg=self.BG_WHITE, padx=20, pady=16)
        frame.pack(fill=tk.BOTH, expand=True)

        fields = {}
        specs = [
            ("Criminal ID (e.g. CRM-009):", "criminal_id", "CRM-009"),
            ("Full Name:", "full_name", ""),
            ("Alias:", "alias", ""),
            ("Age (12-120):", "age", "32"),
            ("Crime Category:", "crime_category", "Fraud"),
            ("Investigation Notes:", "notes", ""),
        ]
        for label_txt, key, default_val in specs:
            tk.Label(
                frame, text=label_txt, font=("Segoe UI", 9, "bold"), bg=self.BG_WHITE
            ).pack(anchor="w")
            var = tk.StringVar(value=default_val)
            ttk.Entry(frame, textvariable=var, font=("Segoe UI", 9)).pack(
                fill=tk.X, pady=(2, 8)
            )
            fields[key] = var

        row_dd = tk.Frame(frame, bg=self.BG_WHITE)
        row_dd.pack(fill=tk.X, pady=(0, 8))

        gender_var = tk.StringVar(value="Male")
        risk_var = tk.StringVar(value=RiskLevel.HIGH.value)

        tk.Label(row_dd, text="Gender:", font=("Segoe UI", 9, "bold"), bg=self.BG_WHITE).pack(side=tk.LEFT)
        ttk.Combobox(
            row_dd, textvariable=gender_var, values=["Male", "Female", "Other"], state="readonly", width=10
        ).pack(side=tk.LEFT, padx=(4, 14))

        tk.Label(row_dd, text="Risk:", font=("Segoe UI", 9, "bold"), bg=self.BG_WHITE).pack(side=tk.LEFT)
        ttk.Combobox(
            row_dd, textvariable=risk_var, values=[r.value for r in RiskLevel], state="readonly", width=12
        ).pack(side=tk.LEFT, padx=4)

        portrait_var = tk.StringVar(value="")
        tk.Label(
            frame,
            text="Portrait Photo (leave blank to auto-generate synthetic mugshot):",
            font=("Segoe UI", 9, "bold"),
            bg=self.BG_WHITE,
        ).pack(anchor="w")

        p_row = tk.Frame(frame, bg=self.BG_WHITE)
        p_row.pack(fill=tk.X, pady=(2, 12))
        ttk.Entry(p_row, textvariable=portrait_var, font=("Segoe UI", 9)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6)
        )
        tk.Button(
            p_row,
            text="Browse...",
            font=("Segoe UI", 8, "bold"),
            bg="#E2E8F0",
            relief=tk.FLAT,
            padx=8,
            command=lambda: portrait_var.set(
                filedialog.askopenfilename(
                    filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp")]
                )
            ),
        ).pack(side=tk.LEFT)

        def submit_enrollment():
            cid = fields["criminal_id"].get().strip()
            p_path = portrait_var.get().strip()
            try:
                if not p_path:
                    gen = SyntheticPortraitGenerator()
                    p_path = os.path.join(
                        self._engine.data_dir, "portraits", "{0}.png".format(cid)
                    )
                    random_visual = dict(
                        random.choice(SyntheticPortraitGenerator.SAMPLE_SUSPECT_PROFILES)[
                            "visual"
                        ]
                    )
                    gen.generate_portrait(random_visual, p_path)

                self._engine.register_criminal_with_portrait(
                    acting_user=self._current_user,
                    criminal_id=cid,
                    full_name=fields["full_name"].get().strip(),
                    age=int(fields["age"].get().strip()),
                    gender=gender_var.get(),
                    crime_category=fields["crime_category"].get().strip(),
                    portrait_path=p_path,
                    risk_level=risk_var.get(),
                    alias=fields["alias"].get().strip(),
                    notes=fields["notes"].get().strip(),
                )
                self._slice_catalog = self._engine.get_slice_catalog()
                for reg, combo in self._region_combos.items():
                    combo["values"] = [s.feature_label for s in self._slice_catalog[reg]]
                self._refresh_records_table()
                dlg.destroy()
                messagebox.showinfo(
                    "Suspect Enrolled",
                    "Suspect '{0}' enrolled and automatically segmented into 5 facial slices.".format(
                        cid
                    ),
                )
            except (CFISException, ValueError) as exc:
                messagebox.showerror("Enrollment Validation Error", str(exc))

        tk.Button(
            frame,
            text="Enroll Suspect & Slice Portrait",
            font=("Segoe UI", 10, "bold"),
            bg=self.ACCENT_SUCCESS,
            fg="white",
            relief=tk.FLAT,
            pady=8,
            command=submit_enrollment,
        ).pack(fill=tk.X)

    # =========================================================================
    # TAB 3: ANALYTICS & SIMILARITY MATRIX (PANDAS + MATPLOTLIB)
    # =========================================================================

    def _build_analytics_tab(self, parent):
        kpi_bar = tk.Frame(parent, bg=self.BG_LIGHT)
        kpi_bar.pack(fill=tk.X, pady=(0, 10))

        self._kpi_vars = {}
        kpi_defs = [
            ("criminals", "Indexed Suspects", "#1E3A8A"),
            ("slices", "Facial Slices Stored", "#0F766E"),
            ("composites", "Composites Built", "#6D28D9"),
            ("top_score", "Latest Top Match %", "#047857"),
            ("margin", "Top-1 vs Top-2 Margin", "#B45309"),
        ]
        for key, label_txt, color in kpi_defs:
            card = tk.Frame(kpi_bar, bg=color, padx=14, pady=10)
            card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=4)
            tk.Label(
                card, text=label_txt, font=("Segoe UI", 8, "bold"), fg="#E2E8F0", bg=color
            ).pack(anchor="w")
            var = tk.StringVar(value="--")
            tk.Label(
                card, textvariable=var, font=("Segoe UI", 16, "bold"), fg="white", bg=color
            ).pack(anchor="w")
            self._kpi_vars[key] = var

        ctrl = tk.Frame(parent, bg=self.BG_WHITE, padx=12, pady=8)
        ctrl.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            ctrl,
            text="Similarity Matrix & Match Analytics (Powered by NumPy, Pandas & Matplotlib)",
            font=("Segoe UI", 10, "bold"),
            bg=self.BG_WHITE,
        ).pack(side=tk.LEFT)
        tk.Button(
            ctrl,
            text="Refresh Charts",
            font=("Segoe UI", 9, "bold"),
            bg=self.ACCENT,
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=4,
            command=self._refresh_analytics_charts,
        ).pack(side=tk.RIGHT)

        self._analytics_canvas_host = tk.Frame(parent, bg=self.BG_WHITE, padx=8, pady=8)
        self._analytics_canvas_host.pack(fill=tk.BOTH, expand=True)

        self._refresh_analytics_charts()

    def _refresh_analytics_charts(self):
        stats = self._engine.db.get_statistics()
        self._kpi_vars["criminals"].set(str(stats["criminals"]))
        self._kpi_vars["slices"].set(str(stats["slices"]))
        self._kpi_vars["composites"].set(str(stats["composites"]))

        summary = SimilarityMatrixAnalyzer.compute_summary_metrics(self._latest_matches)
        self._kpi_vars["top_score"].set("{0:.2f}%".format(summary["top_score"]))
        self._kpi_vars["margin"].set("+{0:.2f}%".format(summary["discrimination_margin"]))

        for widget in self._analytics_canvas_host.winfo_children():
            widget.destroy()

        if self._latest_matrix_df is None or self._latest_matrix_df.empty:
            tk.Label(
                self._analytics_canvas_host,
                text="Run a facial match on Tab 1 to populate the interactive Similarity Matrix Heatmap & Score Chart.",
                font=("Segoe UI", 11),
                fg=self.TEXT_MUTED,
                bg=self.BG_WHITE,
            ).pack(expand=True)
            return

        df = self._latest_matrix_df
        fig = Figure(figsize=(11.5, 4.6), dpi=96)
        ax1 = fig.add_subplot(121)
        ax2 = fig.add_subplot(122)

        # Chart 1: Ranked Match Score Bar Chart
        names = [
            "{0}\n({1})".format(row["suspect_name"].split()[0], row["criminal_id"])
            for _, row in df.iterrows()
        ][::-1]
        scores = df["overall_score"].tolist()[::-1]
        colors = [
            "#059669" if s >= 90 else ("#2563EB" if s >= 75 else "#94A3B8")
            for s in scores
        ]
        bars = ax1.barh(names, scores, color=colors)
        ax1.set_xlim(0, 108)
        ax1.set_xlabel("Overall Match Score (%)")
        ax1.set_title("Suspect Composite Similarity Ranking", fontweight="bold")
        ax1.axvline(90.0, color="#059669", linestyle="--", linewidth=1, alpha=0.7)
        for bar_obj, val in zip(bars, scores):
            ax1.text(
                val + 1.2,
                bar_obj.get_y() + bar_obj.get_height() / 2.0,
                "{0:.1f}%".format(val),
                va="center",
                fontsize=8,
            )

        # Chart 2: Per-Region Similarity Matrix Heatmap
        region_cols = [r.value for r in FacialRegion.ordered_regions()]
        short_labels = ["Hair", "Eyes", "Nose", "Lips", "Jaw"]
        matrix_vals = df[region_cols].to_numpy(dtype=np.float32)
        im = ax2.imshow(matrix_vals, cmap="YlGnBu", aspect="auto", vmin=0, vmax=100)
        ax2.set_xticks(range(len(short_labels)))
        ax2.set_xticklabels(short_labels, fontsize=9)
        ax2.set_yticks(range(len(df)))
        ax2.set_yticklabels(df["criminal_id"].tolist(), fontsize=9)
        ax2.set_title("Regional Similarity Scoring Matrix (%)", fontweight="bold")
        for r_idx in range(matrix_vals.shape[0]):
            for c_idx in range(matrix_vals.shape[1]):
                val = matrix_vals[r_idx, c_idx]
                txt_col = "white" if val > 62 else "#0F172A"
                ax2.text(
                    c_idx,
                    r_idx,
                    "{0:.0f}".format(val),
                    ha="center",
                    va="center",
                    color=txt_col,
                    fontsize=8,
                )
        fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self._analytics_canvas_host)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # =========================================================================
    # TAB 4: ADMINISTRATOR USER MANAGEMENT & AUDIT LOGS
    # =========================================================================

    def _build_admin_tab(self, parent):
        top_pane = tk.Frame(parent, bg=self.BG_WHITE, padx=12, pady=12)
        top_pane.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        hdr = tk.Frame(top_pane, bg=self.BG_WHITE)
        hdr.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            hdr,
            text="Registered Users & Polymorphic Role Hierarchy",
            font=("Segoe UI", 10, "bold"),
            bg=self.BG_WHITE,
        ).pack(side=tk.LEFT)
        tk.Button(
            hdr,
            text="+ Add User Account",
            font=("Segoe UI", 9, "bold"),
            bg=self.ACCENT_SUCCESS,
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=4,
            command=self._open_add_user_dialog,
        ).pack(side=tk.RIGHT)

        u_cols = ("id", "username", "name", "role", "active", "perms", "summary")
        self._users_tree = ttk.Treeview(
            top_pane, columns=u_cols, show="headings", height=6
        )
        u_defs = {
            "id": ("User ID", 95),
            "username": ("Username", 95),
            "name": ("Full Name", 170),
            "role": ("Role Subclass", 105),
            "active": ("Active", 60),
            "perms": ("Perms", 55),
            "summary": ("Polymorphic describe_role()", 440),
        }
        for k, (title, w) in u_defs.items():
            self._users_tree.heading(k, text=title)
            self._users_tree.column(k, width=w, anchor=tk.W if k == "summary" else tk.CENTER)
        self._users_tree.pack(fill=tk.BOTH, expand=True)

        bot_pane = tk.Frame(parent, bg=self.BG_WHITE, padx=12, pady=12)
        bot_pane.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            bot_pane,
            text="System Security & Forensic Audit Trail (SQLite)",
            font=("Segoe UI", 10, "bold"),
            bg=self.BG_WHITE,
        ).pack(anchor="w", pady=(0, 6))

        a_cols = ("log_id", "ts", "user", "role", "action", "details")
        self._audit_tree = ttk.Treeview(
            bot_pane, columns=a_cols, show="headings", height=9
        )
        a_defs = {
            "log_id": ("ID", 48),
            "ts": ("Timestamp", 140),
            "user": ("Username", 95),
            "role": ("Role", 100),
            "action": ("Action", 145),
            "details": ("Details", 480),
        }
        for k, (title, w) in a_defs.items():
            self._audit_tree.heading(k, text=title)
            self._audit_tree.column(k, width=w, anchor=tk.W if k == "details" else tk.CENTER)
        self._audit_tree.pack(fill=tk.BOTH, expand=True)

        self._refresh_admin_views()

    def _refresh_admin_views(self):
        if not self._current_user.can_perform(ActionPermission.MANAGE_USERS):
            return
        for item in self._users_tree.get_children():
            self._users_tree.delete(item)
        for usr in self._engine.list_users(self._current_user):
            self._users_tree.insert(
                "",
                tk.END,
                values=(
                    usr.user_id,
                    usr.username,
                    usr.full_name,
                    usr.get_role(),
                    "Yes" if usr.is_active else "No",
                    len(usr.get_permissions()),
                    usr.describe_role(),
                ),
            )

        for item in self._audit_tree.get_children():
            self._audit_tree.delete(item)
        for log in self._engine.get_audit_logs(self._current_user, limit=40):
            self._audit_tree.insert(
                "",
                tk.END,
                values=(
                    log["log_id"],
                    log["timestamp"],
                    log["username"],
                    log["role"],
                    log["action"],
                    log["details"],
                ),
            )

    def _open_add_user_dialog(self):
        dlg = tk.Toplevel(self._root)
        dlg.title("Create New User Account")
        dlg.geometry("400x380")
        dlg.configure(bg=self.BG_WHITE)
        dlg.transient(self._root)
        dlg.grab_set()

        frame = tk.Frame(dlg, bg=self.BG_WHITE, padx=20, pady=16)
        frame.pack(fill=tk.BOTH, expand=True)

        role_var = tk.StringVar(value="Operator")
        tk.Label(frame, text="Role Subclass:", font=("Segoe UI", 9, "bold"), bg=self.BG_WHITE).pack(anchor="w")
        ttk.Combobox(
            frame, textvariable=role_var, values=["Administrator", "Operator", "Witness"], state="readonly"
        ).pack(fill=tk.X, pady=(2, 8))

        vars_map = {}
        for lbl, key, default_v in (
            ("User ID (e.g. USR-OP-02):", "uid", "USR-OP-02"),
            ("Username:", "username", ""),
            ("Full Name:", "full_name", ""),
            ("Password (min 6 chars):", "password", "secure123"),
        ):
            tk.Label(frame, text=lbl, font=("Segoe UI", 9, "bold"), bg=self.BG_WHITE).pack(anchor="w")
            v = tk.StringVar(value=default_v)
            ttk.Entry(frame, textvariable=v, show="*" if key == "password" else "").pack(
                fill=tk.X, pady=(2, 8)
            )
            vars_map[key] = v

        def submit_user():
            role = role_var.get()
            try:
                if role == "Administrator":
                    new_u = Administrator(
                        user_id=vars_map["uid"].get().strip(),
                        username=vars_map["username"].get().strip(),
                        full_name=vars_map["full_name"].get().strip(),
                        password=vars_map["password"].get(),
                    )
                elif role == "Operator":
                    new_u = Operator(
                        user_id=vars_map["uid"].get().strip(),
                        username=vars_map["username"].get().strip(),
                        full_name=vars_map["full_name"].get().strip(),
                        password=vars_map["password"].get(),
                    )
                else:
                    new_u = Witness(
                        user_id=vars_map["uid"].get().strip(),
                        username=vars_map["username"].get().strip(),
                        full_name=vars_map["full_name"].get().strip(),
                        password=vars_map["password"].get(),
                    )
                self._engine.create_user(self._current_user, new_u)
                self._refresh_admin_views()
                dlg.destroy()
                messagebox.showinfo(
                    "User Created",
                    "Account '{0}' created with role '{1}'.".format(
                        new_u.username, new_u.get_role()
                    ),
                )
            except CFISException as exc:
                messagebox.showerror("User Validation Error", str(exc))

        tk.Button(
            frame,
            text="Create User Account",
            font=("Segoe UI", 10, "bold"),
            bg=self.ACCENT_SUCCESS,
            fg="white",
            relief=tk.FLAT,
            pady=8,
            command=submit_user,
        ).pack(fill=tk.X, pady=(8, 0))

    def run(self):
        """Start the Tkinter event loop."""
        self._root.mainloop()


def launch_dashboard(engine):
    """Instantiate and run the CFIS Tkinter dashboard application."""
    app = CFISDashboardApp(engine)
    app.run()
