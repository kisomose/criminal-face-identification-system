"""
Procedural synthetic forensic mugshot portrait generator using Pillow.

Generates anatomically aligned 300x360 suspect portraits with distinct
hair, eye/eyebrow, nose, mouth/mustache, and jawline/beard traits so that:
1. The system works immediately out of the box with rich visual data.
2. Cropped slices align naturally across different suspects on the canvas.
3. Operators can also generate or upload new suspect portraits anytime.
"""

import os
from PIL import Image, ImageDraw, ImageFilter

from cfis.models.enums import FacialRegion


class SyntheticPortraitGenerator:
    """Creates visually distinct, anatomically aligned synthetic mugshots."""

    WIDTH = 300
    HEIGHT = 360

    SAMPLE_SUSPECT_PROFILES = [
        {
            "criminal_id": "CRM-001",
            "full_name": "Marcus Okello",
            "alias": "Shadow",
            "age": 34,
            "gender": "Male",
            "crime_category": "Armed Robbery",
            "risk_level": "CRITICAL",
            "notes": "Spotted near Kampala industrial depot; distinct square jaw and dark rim glasses.",
            "visual": {
                "bg": (214, 222, 232),
                "skin": (122, 78, 52),
                "skin_shadow": (96, 58, 36),
                "hair_color": (25, 22, 20),
                "hair_style": "short_fade",
                "eye_color": (42, 28, 18),
                "eyebrow_style": "thick",
                "glasses": True,
                "nose_style": "broad",
                "mouth_style": "stern",
                "mustache": True,
                "beard_style": "goatee",
                "jaw_shape": "square",
                "scar": False,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Short Fade - Dark Hair",
                FacialRegion.EYES_EYEBROWS: "Thick Brows + Dark Glasses",
                FacialRegion.NOSE: "Broad Nose Bridge",
                FacialRegion.LIPS_MOUTH: "Stern Mouth + Mustache",
                FacialRegion.JAW_CHIN: "Square Jaw + Goatee",
            },
        },
        {
            "criminal_id": "CRM-002",
            "full_name": "Elena Vance",
            "alias": "Viper",
            "age": 29,
            "gender": "Female",
            "crime_category": "Cyber Fraud & Identity Theft",
            "risk_level": "HIGH",
            "notes": "Linked to cross-border financial intrusion ring; sharp arched brows and auburn hair.",
            "visual": {
                "bg": (222, 226, 234),
                "skin": (226, 186, 158),
                "skin_shadow": (198, 154, 126),
                "hair_color": (128, 48, 28),
                "hair_style": "long_swept",
                "eye_color": (46, 112, 86),
                "eyebrow_style": "arched",
                "glasses": False,
                "nose_style": "narrow",
                "mouth_style": "full_red",
                "mustache": False,
                "beard_style": "none",
                "jaw_shape": "pointed",
                "scar": False,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Auburn Long Swept Hair",
                FacialRegion.EYES_EYEBROWS: "Green Eyes + Arched Brows",
                FacialRegion.NOSE: "Narrow Straight Nose",
                FacialRegion.LIPS_MOUTH: "Full Crimson Lips",
                FacialRegion.JAW_CHIN: "Narrow Pointed Chin",
            },
        },
        {
            "criminal_id": "CRM-003",
            "full_name": "Derrick Kato",
            "alias": "Ironfist",
            "age": 41,
            "gender": "Male",
            "crime_category": "Vehicle Trafficking",
            "risk_level": "HIGH",
            "notes": "Known for operating forged transit plates; heavy full beard and shaved crown.",
            "visual": {
                "bg": (208, 218, 226),
                "skin": (146, 98, 68),
                "skin_shadow": (118, 74, 48),
                "hair_color": (34, 30, 28),
                "hair_style": "bald_receding",
                "eye_color": (52, 36, 24),
                "eyebrow_style": "angled",
                "glasses": False,
                "nose_style": "aquiline",
                "mouth_style": "wide",
                "mustache": True,
                "beard_style": "full_beard",
                "jaw_shape": "square",
                "scar": True,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Shaved / Receding Hairline",
                FacialRegion.EYES_EYEBROWS: "Angled Brows + Cheek Scar",
                FacialRegion.NOSE: "Aquiline Prominent Nose",
                FacialRegion.LIPS_MOUTH: "Wide Mouth + Heavy Mustache",
                FacialRegion.JAW_CHIN: "Full Thick Beard",
            },
        },
        {
            "criminal_id": "CRM-004",
            "full_name": "Nadia Namukasa",
            "alias": "Silks",
            "age": 26,
            "gender": "Female",
            "crime_category": "Counterfeit Currency",
            "risk_level": "MEDIUM",
            "notes": "Suspected courier for counterfeit notes; voluminous curly afro and warm brown eyes.",
            "visual": {
                "bg": (225, 223, 232),
                "skin": (104, 64, 42),
                "skin_shadow": (80, 46, 28),
                "hair_color": (20, 18, 18),
                "hair_style": "afro",
                "eye_color": (48, 30, 18),
                "eyebrow_style": "arched",
                "glasses": False,
                "nose_style": "button",
                "mouth_style": "smiling",
                "mustache": False,
                "beard_style": "none",
                "jaw_shape": "oval",
                "scar": False,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Voluminous Dark Afro",
                FacialRegion.EYES_EYEBROWS: "Wide Almond Eyes",
                FacialRegion.NOSE: "Rounded Button Nose",
                FacialRegion.LIPS_MOUTH: "Slight Smile Full Lips",
                FacialRegion.JAW_CHIN: "Smooth Oval Jawline",
            },
        },
        {
            "criminal_id": "CRM-005",
            "full_name": "Viktor Petrov",
            "alias": "Ghost",
            "age": 47,
            "gender": "Male",
            "crime_category": "Corporate Espionage",
            "risk_level": "CRITICAL",
            "notes": "Silver-gray parted hair and blue eyes; avoids direct surveillance cameras.",
            "visual": {
                "bg": (212, 220, 228),
                "skin": (234, 198, 174),
                "skin_shadow": (204, 168, 144),
                "hair_color": (132, 136, 144),
                "hair_style": "parted",
                "eye_color": (64, 114, 166),
                "eyebrow_style": "thin",
                "glasses": True,
                "nose_style": "narrow",
                "mouth_style": "thin",
                "mustache": False,
                "beard_style": "stubble",
                "jaw_shape": "square",
                "scar": False,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Silver-Gray Side Part",
                FacialRegion.EYES_EYEBROWS: "Blue Eyes + Thin Glasses",
                FacialRegion.NOSE: "Sharp Narrow Nose",
                FacialRegion.LIPS_MOUTH: "Thin Straight Mouth",
                FacialRegion.JAW_CHIN: "Light Gray Stubble Jaw",
            },
        },
        {
            "criminal_id": "CRM-006",
            "full_name": "Samuel Mugisha",
            "alias": "Hawk",
            "age": 31,
            "gender": "Male",
            "crime_category": "Burglary & Breaking",
            "risk_level": "MEDIUM",
            "notes": "Distinct braided locs silhouette and thin mustache; operates at night.",
            "visual": {
                "bg": (218, 224, 220),
                "skin": (132, 86, 56),
                "skin_shadow": (104, 66, 40),
                "hair_color": (28, 24, 22),
                "hair_style": "locs",
                "eye_color": (44, 30, 20),
                "eyebrow_style": "thick",
                "glasses": False,
                "nose_style": "broad",
                "mouth_style": "neutral",
                "mustache": True,
                "beard_style": "stubble",
                "jaw_shape": "oval",
                "scar": False,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Dark Braided Locs",
                FacialRegion.EYES_EYEBROWS: "Deep-Set Dark Eyes",
                FacialRegion.NOSE: "Wide Flat Nose",
                FacialRegion.LIPS_MOUTH: "Neutral Lips + Thin Mustache",
                FacialRegion.JAW_CHIN: "Oval Jaw + Light Stubble",
            },
        },
        {
            "criminal_id": "CRM-007",
            "full_name": "Amina Hassan",
            "alias": "Mirage",
            "age": 35,
            "gender": "Female",
            "crime_category": "Customs Smuggling",
            "risk_level": "HIGH",
            "notes": "Uses multiple aliases across border checkpoints; dark wavy hair and glasses.",
            "visual": {
                "bg": (224, 220, 216),
                "skin": (188, 140, 106),
                "skin_shadow": (158, 112, 80),
                "hair_color": (38, 26, 20),
                "hair_style": "curly",
                "eye_color": (72, 48, 26),
                "eyebrow_style": "thick",
                "glasses": True,
                "nose_style": "aquiline",
                "mouth_style": "full_red",
                "mustache": False,
                "beard_style": "none",
                "jaw_shape": "oval",
                "scar": False,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Dark Wavy Curly Hair",
                FacialRegion.EYES_EYEBROWS: "Hazel Eyes + Glasses",
                FacialRegion.NOSE: "Curved Aquiline Nose",
                FacialRegion.LIPS_MOUTH: "Defined Full Lips",
                FacialRegion.JAW_CHIN: "Rounded Chin Contour",
            },
        },
        {
            "criminal_id": "CRM-008",
            "full_name": "Lucas Mbeki",
            "alias": "Sparks",
            "age": 24,
            "gender": "Male",
            "crime_category": "ATM Skimming",
            "risk_level": "LOW",
            "notes": "Young technical suspect with blonde-tinted buzz cut and narrow chin.",
            "visual": {
                "bg": (216, 224, 236),
                "skin": (168, 118, 84),
                "skin_shadow": (138, 92, 62),
                "hair_color": (164, 128, 62),
                "hair_style": "buzz",
                "eye_color": (60, 44, 28),
                "eyebrow_style": "angled",
                "glasses": False,
                "nose_style": "button",
                "mouth_style": "smiling",
                "mustache": False,
                "beard_style": "goatee",
                "jaw_shape": "pointed",
                "scar": True,
            },
            "hints": {
                FacialRegion.HAIR_FOREHEAD: "Blonde-Tinted Buzz Cut",
                FacialRegion.EYES_EYEBROWS: "Angled Brows + Small Scar",
                FacialRegion.NOSE: "Short Compact Nose",
                FacialRegion.LIPS_MOUTH: "Slight Smirk Mouth",
                FacialRegion.JAW_CHIN: "Narrow Chin + Trim Goatee",
            },
        },
    ]

    def generate_portrait(self, visual_config, output_path):
        """Render a synthetic forensic portrait PNG from a visual trait dict."""
        img = Image.new("RGB", (self.WIDTH, self.HEIGHT), visual_config["bg"])
        draw = ImageDraw.Draw(img)

        # Draw subtle mugshot height gridlines in background
        grid_color = tuple(max(0, c - 14) for c in visual_config["bg"])
        for y_line in range(30, self.HEIGHT, 30):
            draw.line([(0, y_line), (self.WIDTH, y_line)], fill=grid_color, width=1)

        skin = visual_config["skin"]
        skin_shadow = visual_config["skin_shadow"]
        hair = visual_config["hair_color"]
        eye_color = visual_config["eye_color"]

        # Neck and shirt collar at very bottom
        draw.rectangle([118, 298, 182, 360], fill=skin_shadow)
        draw.polygon([(52, 360), (118, 326), (182, 326), (248, 360)], fill=(45, 55, 72))

        # Back hair layer for long / afro / curly styles
        hair_style = visual_config.get("hair_style", "short_fade")
        if hair_style == "afro":
            draw.ellipse([36, 12, 264, 198], fill=hair)
        elif hair_style == "long_swept":
            draw.rounded_rectangle([48, 22, 252, 315], radius=64, fill=hair)
        elif hair_style == "curly":
            for cx in range(58, 246, 26):
                draw.ellipse([cx - 22, 16, cx + 22, 76], fill=hair)
            draw.ellipse([44, 48, 102, 260], fill=hair)
            draw.ellipse([198, 48, 256, 260], fill=hair)
        elif hair_style == "locs":
            for lx in range(58, 244, 18):
                draw.rounded_rectangle([lx - 6, 22, lx + 6, 268], radius=5, fill=hair)

        # Ears
        draw.ellipse([54, 148, 86, 206], fill=skin_shadow)
        draw.ellipse([214, 148, 246, 206], fill=skin_shadow)

        # Head base + jawline contour
        jaw_shape = visual_config.get("jaw_shape", "oval")
        if jaw_shape == "square":
            draw.rounded_rectangle([68, 52, 232, 312], radius=46, fill=skin)
            draw.rectangle([76, 220, 224, 304], fill=skin)
            draw.rounded_rectangle([76, 240, 224, 316], radius=24, fill=skin)
        elif jaw_shape == "pointed":
            draw.ellipse([68, 52, 232, 270], fill=skin)
            draw.polygon([(74, 206), (150, 322), (226, 206)], fill=skin)
        else:
            draw.ellipse([68, 50, 232, 318], fill=skin)

        # Subtle cheek contour shading
        draw.arc([76, 62, 224, 308], start=20, end=160, fill=skin_shadow, width=3)

        # Top hair layer (band 0: 0..90)
        if hair_style == "short_fade":
            draw.chord([64, 28, 236, 152], start=180, end=360, fill=hair)
            draw.rectangle([68, 66, 232, 92], fill=hair)
        elif hair_style == "buzz":
            draw.chord([68, 40, 232, 146], start=180, end=360, fill=hair)
        elif hair_style == "parted":
            draw.chord([62, 24, 238, 152], start=180, end=360, fill=hair)
            draw.polygon([(66, 86), (190, 56), (234, 88), (234, 102), (66, 102)], fill=hair)
            draw.line([(106, 48), (118, 86)], fill=skin, width=3)
        elif hair_style == "bald_receding":
            draw.pieslice([64, 66, 98, 134], start=90, end=270, fill=hair)
            draw.pieslice([202, 66, 236, 134], start=270, end=90, fill=hair)
        elif hair_style in ("long_swept", "curly", "afro", "locs"):
            draw.chord([62, 24, 238, 148], start=180, end=360, fill=hair)

        # Eyebrows & Eyes (band 1: 90..165)
        brow_style = visual_config.get("eyebrow_style", "thick")
        brow_width = 7 if brow_style == "thick" else 4
        if brow_style == "arched":
            draw.arc([88, 106, 138, 134], start=195, end=345, fill=hair, width=brow_width)
            draw.arc([162, 106, 212, 134], start=195, end=345, fill=hair, width=brow_width)
        elif brow_style == "angled":
            draw.line([(88, 114), (138, 122)], fill=hair, width=brow_width + 1)
            draw.line([(162, 122), (212, 114)], fill=hair, width=brow_width + 1)
        else:
            draw.line([(88, 116), (138, 116)], fill=hair, width=brow_width)
            draw.line([(162, 116), (212, 116)], fill=hair, width=brow_width)

        # Eyes (whites, iris, pupil, eyelid)
        for ex in (114, 186):
            draw.ellipse([ex - 19, 130, ex + 19, 152], fill=(246, 248, 250), outline=(45, 38, 36), width=2)
            draw.ellipse([ex - 8, 133, ex + 8, 149], fill=eye_color)
            draw.ellipse([ex - 4, 137, ex + 4, 145], fill=(15, 15, 18))
            draw.ellipse([ex - 2, 135, ex + 1, 138], fill=(255, 255, 255))

        if visual_config.get("glasses"):
            frame_col = (28, 32, 42)
            draw.rounded_rectangle([84, 123, 142, 158], radius=8, outline=frame_col, width=4)
            draw.rounded_rectangle([158, 123, 216, 158], radius=8, outline=frame_col, width=4)
            draw.line([(142, 139), (158, 139)], fill=frame_col, width=4)

        if visual_config.get("scar"):
            draw.line([(194, 146), (214, 162)], fill=(156, 72, 68), width=3)

        # Nose (band 2: 165..234)
        nose_style = visual_config.get("nose_style", "broad")
        if nose_style == "broad":
            draw.polygon([(144, 168), (156, 168), (170, 218), (130, 218)], fill=skin_shadow)
            draw.ellipse([128, 208, 146, 224], fill=skin_shadow)
            draw.ellipse([154, 208, 172, 224], fill=skin_shadow)
            draw.ellipse([136, 214, 144, 220], fill=(42, 26, 20))
            draw.ellipse([156, 214, 164, 220], fill=(42, 26, 20))
        elif nose_style == "narrow":
            draw.line([(150, 168), (146, 218), (158, 220)], fill=skin_shadow, width=4)
            draw.line([(143, 219), (157, 219)], fill=(58, 38, 30), width=2)
        elif nose_style == "aquiline":
            draw.polygon([(147, 168), (155, 168), (160, 218), (140, 222)], fill=skin_shadow)
            draw.arc([136, 208, 164, 226], start=10, end=170, fill=(52, 34, 26), width=3)
        else:  # button
            draw.line([(150, 172), (150, 210)], fill=skin_shadow, width=3)
            draw.ellipse([136, 204, 164, 224], fill=skin_shadow)
            draw.ellipse([140, 214, 147, 220], fill=(46, 30, 24))
            draw.ellipse([153, 214, 160, 220], fill=(46, 30, 24))

        # Lips / Mouth & Mustache (band 3: 234..295)
        mouth_style = visual_config.get("mouth_style", "neutral")
        if visual_config.get("mustache"):
            draw.chord([112, 236, 188, 266], start=180, end=360, fill=hair)

        if mouth_style == "full_red":
            lip_col = (168, 56, 68)
            draw.ellipse([120, 252, 180, 276], fill=lip_col)
            draw.line([(120, 264), (180, 264)], fill=(96, 28, 36), width=2)
        elif mouth_style == "smiling":
            lip_col = (144, 72, 72)
            draw.arc([116, 242, 184, 278], start=15, end=165, fill=lip_col, width=7)
        elif mouth_style == "stern":
            draw.line([(120, 266), (180, 266)], fill=(78, 44, 42), width=5)
            draw.line([(120, 266), (114, 272)], fill=(78, 44, 42), width=3)
            draw.line([(180, 266), (186, 272)], fill=(78, 44, 42), width=3)
        elif mouth_style == "wide":
            draw.rounded_rectangle([110, 256, 190, 274], radius=7, fill=(134, 74, 68))
            draw.line([(112, 265), (188, 265)], fill=(68, 34, 32), width=2)
        elif mouth_style == "thin":
            draw.line([(124, 264), (176, 264)], fill=(122, 68, 66), width=3)
        else:
            draw.rounded_rectangle([122, 256, 178, 272], radius=6, fill=(136, 76, 70))
            draw.line([(124, 264), (176, 264)], fill=(72, 38, 34), width=2)

        # Beard / Chin (band 4: 295..360)
        beard_style = visual_config.get("beard_style", "none")
        if beard_style == "full_beard":
            draw.chord([72, 240, 228, 326], start=0, end=180, fill=hair)
            # Keep mouth visible over upper beard edge
            draw.rounded_rectangle([118, 256, 182, 274], radius=6, fill=(134, 74, 68))
        elif beard_style == "goatee":
            draw.chord([118, 274, 182, 324], start=0, end=180, fill=hair)
        elif beard_style == "stubble":
            stubble_col = tuple(max(0, c - 26) for c in skin_shadow)
            for sx in range(84, 218, 6):
                for sy in range(282, 316, 6):
                    if ((sx - 150) ** 2) / 4800.0 + ((sy - 280) ** 2) / 1400.0 <= 1.0:
                        draw.point((sx, sy), fill=stubble_col)

        # Slight anti-aliasing smoothness
        img = img.filter(ImageFilter.SMOOTH)

        parent_dir = os.path.dirname(output_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        img.save(output_path, format="PNG")
        return output_path
