"""
CelebA Real-Portrait Dataset Importer for CFIS.

Reads Kaggle CelebA aligned face images along with official landmark and
facial-attribute CSV tables, filters for sharp, strictly frontal portraits
across diverse facial traits, aligns them via LandmarkAlignedSlicer, generates
anonymized eyewitness feature labels directly from CelebA attributes, and
enrolls them into CFIS with fictional investigative suspect dossiers (preserving
ethics and privacy).
"""

import os

import pandas as pd

from cfis.exceptions import ValidationError
from cfis.models.enums import FacialRegion, RiskLevel
from cfis.processing.image_processor import LandmarkAlignedSlicer


class CelebADatasetImporter:
    """Selects diverse frontal CelebA portraits and enrolls them into CFIS."""

    FICTIONAL_DOSSIERS = [
        ("Marcus Okello", "Shadow", 34, "Armed Robbery", RiskLevel.CRITICAL),
        ("Elena Vance", "Viper", 29, "Cyber Fraud & Identity Theft", RiskLevel.HIGH),
        ("Derrick Kato", "Ironfist", 42, "Vehicle Trafficking", RiskLevel.HIGH),
        ("Nadia Namukasa", "Silks", 27, "Counterfeit Currency", RiskLevel.MEDIUM),
        ("Viktor Petrov", "Ghost", 48, "Corporate Espionage", RiskLevel.CRITICAL),
        ("Samuel Mugisha", "Hawk", 31, "Burglary & Breaking", RiskLevel.MEDIUM),
        ("Amina Hassan", "Mirage", 35, "Customs Smuggling", RiskLevel.HIGH),
        ("Lucas Mbeki", "Sparks", 25, "ATM Skimming", RiskLevel.LOW),
        ("David Ssemwogerere", "Broker", 39, "Wire Transfer Fraud", RiskLevel.HIGH),
        ("Sophia Lindqvist", "Frost", 32, "Art Forgery", RiskLevel.MEDIUM),
        ("Hassan Kiggundu", "Torque", 44, "Cargo Hijacking", RiskLevel.CRITICAL),
        ("Claire Mutesi", "Cipher", 28, "Phishing Syndicate", RiskLevel.HIGH),
        ("Robert Ochieng", "Rook", 36, "Warehouse Theft", RiskLevel.MEDIUM),
        ("Isabel Morales", "Velvet", 30, "Document Counterfeiting", RiskLevel.MEDIUM),
        ("Patrick Tumusiime", "Anchor", 46, "Maritime Contraband", RiskLevel.HIGH),
        ("Grace Akello", "Prism", 26, "Credit Card Cloning", RiskLevel.MEDIUM),
        ("Kenneth Baluku", "Ridge", 40, "Illegal Arms Brokering", RiskLevel.CRITICAL),
        ("Hannah Byaruhanga", "Echo", 33, "Insurance Fraud", RiskLevel.LOW),
        ("Martin Lubega", "Flint", 37, "Commercial Burglary", RiskLevel.MEDIUM),
        ("Rebecca Nakato", "Loom", 29, "Money Laundering", RiskLevel.HIGH),
    ]

    # Diversity buckets ensuring varied glasses, beards, hair colors, genders
    DIVERSITY_FILTERS = [
        ("Male", {"Eyeglasses": 1, "No_Beard": -1}),
        ("Female", {"Blond_Hair": 1, "Smiling": 1}),
        ("Male", {"Mustache": 1, "No_Beard": -1}),
        ("Female", {"Black_Hair": 1, "Wavy_Hair": 1}),
        ("Male", {"Gray_Hair": 1}),
        ("Male", {"Goatee": 1}),
        ("Female", {"Eyeglasses": 1}),
        ("Male", {"Young": 1, "No_Beard": 1, "Black_Hair": 1}),
        ("Male", {"Bald": 1}),
        ("Female", {"Brown_Hair": 1, "Arched_Eyebrows": 1}),
        ("Male", {"Eyeglasses": 1, "No_Beard": 1}),
        ("Female", {"Straight_Hair": 1, "Smiling": -1}),
        ("Male", {"Brown_Hair": 1, "Bushy_Eyebrows": 1}),
        ("Female", {"Big_Lips": 1, "Wavy_Hair": 1}),
        ("Male", {"Receding_Hairline": 1}),
        ("Female", {"Bangs": 1}),
        ("Male", {"5_o_Clock_Shadow": 1, "Smiling": -1}),
        ("Female", {"Blond_Hair": 1, "Smiling": -1}),
        ("Male", {"Blond_Hair": 1}),
        ("Female", {"Black_Hair": 1, "Smiling": 1}),
    ]

    def __init__(self, celeba_root_dir):
        self._root_dir = os.path.abspath(celeba_root_dir)
        self._images_dir = self._resolve_images_dir(self._root_dir)
        self._attr_csv = os.path.join(self._root_dir, "list_attr_celeba.csv")
        self._landmarks_csv = os.path.join(
            self._root_dir, "list_landmarks_align_celeba.csv"
        )

        if not os.path.isfile(self._attr_csv):
            raise ValidationError(
                "CelebA attribute file not found: {0}".format(self._attr_csv)
            )
        if not os.path.isfile(self._landmarks_csv):
            raise ValidationError(
                "CelebA landmarks file not found: {0}".format(self._landmarks_csv)
            )

    @staticmethod
    def _resolve_images_dir(root_dir):
        nested = os.path.join(root_dir, "img_align_celeba", "img_align_celeba")
        direct = os.path.join(root_dir, "img_align_celeba")
        if os.path.isdir(nested):
            return nested
        if os.path.isdir(direct):
            return direct
        raise ValidationError(
            "Could not locate 'img_align_celeba' images folder inside: {0}".format(
                root_dir
            )
        )

    @staticmethod
    def build_feature_hints_from_attrs(attr_row, index_num):
        """Translate CelebA binary attributes into anonymized eyewitness feature labels."""
        # 1. Hair & Forehead
        hair_parts = []
        if int(attr_row.get("Bald", -1)) == 1:
            hair_parts.append("Bald")
        else:
            for col, lbl in (
                ("Black_Hair", "Black"),
                ("Brown_Hair", "Brown"),
                ("Blond_Hair", "Blond"),
                ("Gray_Hair", "Gray"),
            ):
                if int(attr_row.get(col, -1)) == 1:
                    hair_parts.append(lbl)
                    break
            if int(attr_row.get("Wavy_Hair", -1)) == 1:
                hair_parts.append("Wavy Hair")
            elif int(attr_row.get("Straight_Hair", -1)) == 1:
                hair_parts.append("Straight Hair")
            else:
                hair_parts.append("Styled Hair")
            if int(attr_row.get("Bangs", -1)) == 1:
                hair_parts.append("+ Bangs")
            elif int(attr_row.get("Receding_Hairline", -1)) == 1:
                hair_parts.append("(Receding)")
        hair_label = "#{0:02d} {1}".format(index_num, " ".join(hair_parts))

        # 2. Eyes & Eyebrows
        eye_parts = []
        if int(attr_row.get("Eyeglasses", -1)) == 1:
            eye_parts.append("Eyeglasses")
        if int(attr_row.get("Bushy_Eyebrows", -1)) == 1:
            eye_parts.append("Bushy Brows")
        elif int(attr_row.get("Arched_Eyebrows", -1)) == 1:
            eye_parts.append("Arched Brows")
        else:
            eye_parts.append("Natural Brows")
        if int(attr_row.get("Narrow_Eyes", -1)) == 1:
            eye_parts.append("Narrow Eyes")
        elif int(attr_row.get("Bags_Under_Eyes", -1)) == 1:
            eye_parts.append("Deep-Set Eyes")
        else:
            eye_parts.append("Clear Eyes")
        eye_label = "#{0:02d} {1}".format(index_num, " + ".join(eye_parts))

        # 3. Nose
        if int(attr_row.get("Big_Nose", -1)) == 1:
            nose_desc = "Broad Prominent Nose"
        elif int(attr_row.get("Pointy_Nose", -1)) == 1:
            nose_desc = "Pointed Narrow Nose"
        else:
            nose_desc = "Medium Straight Nose"
        nose_label = "#{0:02d} {1}".format(index_num, nose_desc)

        # 4. Lips & Mouth
        mouth_parts = []
        if int(attr_row.get("Big_Lips", -1)) == 1:
            mouth_parts.append("Full Lips")
        else:
            mouth_parts.append("Medium Lips")
        if int(attr_row.get("Smiling", -1)) == 1:
            mouth_parts.append("Smiling")
        elif int(attr_row.get("Mouth_Slightly_Open", -1)) == 1:
            mouth_parts.append("Parted Mouth")
        else:
            mouth_parts.append("Neutral")
        if int(attr_row.get("Mustache", -1)) == 1:
            mouth_parts.append("+ Mustache")
        mouth_label = "#{0:02d} {1}".format(index_num, " ".join(mouth_parts))

        # 5. Jaw & Chin
        jaw_parts = []
        if int(attr_row.get("Goatee", -1)) == 1:
            jaw_parts.append("Goatee Beard")
        elif int(attr_row.get("No_Beard", 1)) == -1:
            jaw_parts.append("Full Beard")
        elif int(attr_row.get("5_o_Clock_Shadow", -1)) == 1:
            jaw_parts.append("Light Stubble")
        else:
            jaw_parts.append("Clean-Shaven")

        if int(attr_row.get("Oval_Face", -1)) == 1:
            jaw_parts.append("Oval Jaw")
        elif int(attr_row.get("Double_Chin", -1)) == 1:
            jaw_parts.append("Broad Chin")
        else:
            jaw_parts.append("Defined Jaw")
        jaw_label = "#{0:02d} {1}".format(index_num, " - ".join(jaw_parts))

        return {
            FacialRegion.HAIR_FOREHEAD: hair_label,
            FacialRegion.EYES_EYEBROWS: eye_label,
            FacialRegion.NOSE: nose_label,
            FacialRegion.LIPS_MOUTH: mouth_label,
            FacialRegion.JAW_CHIN: jaw_label,
        }

    def select_diverse_portraits(self, count=20, scan_limit=15000):
        """
        Scan CelebA metadata for sharp, strictly frontal portraits matching
        diverse facial attribute buckets.
        """
        attrs = pd.read_csv(self._attr_csv, nrows=scan_limit)
        marks = pd.read_csv(self._landmarks_csv, nrows=scan_limit)
        merged = pd.merge(attrs, marks, on="image_id", how="inner")

        # Quality & frontal alignment filter:
        # - Not blurry, no hat, level eyes, centered nose
        frontal = merged[
            (merged["Blurry"] == -1)
            & (merged["Wearing_Hat"] == -1)
            & ((merged["lefteye_y"] - merged["righteye_y"]).abs() <= 2)
            & (merged["lefteye_y"] >= 106)
            & (merged["lefteye_y"] <= 116)
            & (merged["nose_x"] >= 84)
            & (merged["nose_x"] <= 95)
            & ((merged["righteye_x"] - merged["lefteye_x"]) >= 34)
            & ((merged["righteye_x"] - merged["lefteye_x"]) <= 42)
        ].copy()

        selected_rows = []
        used_ids = set()

        target_count = min(count, len(self.FICTIONAL_DOSSIERS))
        for idx in range(target_count):
            gender_req, conds = self.DIVERSITY_FILTERS[idx % len(self.DIVERSITY_FILTERS)]
            male_val = 1 if gender_req == "Male" else -1

            subset = frontal[
                (frontal["Male"] == male_val) & (~frontal["image_id"].isin(used_ids))
            ]
            for col, val in conds.items():
                if col in subset.columns:
                    narrowed = subset[subset[col] == val]
                    if not narrowed.empty:
                        subset = narrowed

            # Verify image file exists on disk
            chosen = None
            for _, candidate in subset.head(15).iterrows():
                img_path = os.path.join(self._images_dir, str(candidate["image_id"]))
                if os.path.isfile(img_path):
                    chosen = candidate
                    break

            if chosen is None:
                fallback = frontal[~frontal["image_id"].isin(used_ids)]
                for _, candidate in fallback.head(20).iterrows():
                    img_path = os.path.join(self._images_dir, str(candidate["image_id"]))
                    if os.path.isfile(img_path):
                        chosen = candidate
                        break

            if chosen is not None:
                used_ids.add(str(chosen["image_id"]))
                selected_rows.append(chosen)

        return selected_rows

    def import_into_engine(self, engine, acting_user, count=20, replace_existing=True):
        """
        Import selected CelebA real portraits into IdentificationEngine,
        landmark-align them, slice each into 5 strips, and persist in SQLite.
        """
        selected_rows = self.select_diverse_portraits(count=count)
        if not selected_rows:
            raise ValidationError("No qualifying CelebA portraits were found.")

        if replace_existing:
            existing = engine.db.list_criminal_records()
            for rec in existing:
                engine.db.delete_criminal_record(rec.criminal_id)

        # Switch engine to LandmarkAlignedSlicer for real photographic geometry
        slicer = LandmarkAlignedSlicer()
        engine.set_image_processor(slicer)

        portraits_out = os.path.join(engine.data_dir, "portraits")
        os.makedirs(portraits_out, exist_ok=True)

        enrolled_records = []
        for idx, row in enumerate(selected_rows, start=1):
            img_id = str(row["image_id"])
            src_path = os.path.join(self._images_dir, img_id)
            cid = "CRM-{0:03d}".format(idx)
            aligned_path = os.path.join(portraits_out, "{0}.png".format(cid))

            landmarks = {
                "lefteye_x": float(row["lefteye_x"]),
                "lefteye_y": float(row["lefteye_y"]),
                "righteye_x": float(row["righteye_x"]),
                "righteye_y": float(row["righteye_y"]),
                "nose_x": float(row["nose_x"]),
                "nose_y": float(row["nose_y"]),
            }
            LandmarkAlignedSlicer.align_celeba_portrait(
                src_path, aligned_path, landmarks=landmarks
            )

            full_name, alias, base_age, crime_cat, risk_lvl = self.FICTIONAL_DOSSIERS[
                (idx - 1) % len(self.FICTIONAL_DOSSIERS)
            ]
            gender_str = "Male" if int(row["Male"]) == 1 else "Female"
            age_val = base_age if int(row["Young"]) == 1 else max(38, base_age + 8)
            hints = self.build_feature_hints_from_attrs(row, idx)
            notes = (
                "Simulated forensic dossier using aligned CelebA research portrait "
                "({0}). Fictional suspect metadata used for ethical academic testing."
            ).format(img_id)

            record = engine.register_criminal_with_portrait(
                acting_user=acting_user,
                criminal_id=cid,
                full_name=full_name,
                age=age_val,
                gender=gender_str,
                crime_category=crime_cat,
                portrait_path=aligned_path,
                risk_level=risk_lvl,
                alias=alias,
                notes=notes,
                feature_hints=hints,
            )
            enrolled_records.append(record)

        return enrolled_records
