# Criminal Face Identification System (CFIS) — Object-Oriented Architecture

**Author:** Kisomose Tonny (MSc. Computer Science 1:1, Uganda Christian University)  
**Course:** CSC8101 / CSC2105 — Object-Oriented Programming  
**Tech Stack:** Python 3, Tkinter, Pillow, NumPy, Pandas, Matplotlib, SQLite3, Pytest

---

## Overview

The **Criminal Face Identification System (CFIS)** is an interactive, object-oriented forensic software application designed to bridge eyewitness memory recall with structured criminal database retrieval when surveillance footage is low-resolution, blurred, or incomplete.

### Key Features
- **Automated 5-Band Facial Segmentation (`cfis/processing/`):** Normalizes suspect portraits (`300 x 360`) and slices them into five anatomical regions (`hair_forehead`, `eyes_eyebrows`, `nose`, `lips_mouth`, `jaw_chin`), with NumPy linear alpha-feathering seam blending (`EnhancedBlendedSlicer`).
- **Interactive Reconstruction Canvas (`cfis/gui/`):** Role-adaptive Tkinter desktop dashboard enabling eyewitnesses and operators to assemble suspect composites in real time, preview blended reconstructions, inspect sliced strips, and view embedded Matplotlib similarity heatmaps.
- **Polymorphic Matching & Similarity Matrices (`cfis/matching/`):** Runtime-swappable matching algorithms (`SliceFeatureMatcher`, `PixelHistogramMatcher`, `HybridCompositeMatcher`) achieving **99.5%+ match accuracy** on exact reconstructions and generating Pandas similarity matrices.
- **Role-Based Access Control (RBAC) & Data Integrity (`cfis/models/`, `cfis/database/`):** Encapsulated `User` hierarchy (`Administrator`, `Operator`, `Witness`), PBKDF2-HMAC-SHA256 password hashing, strict `CaseStatus` finite state machine, SQLite3 foreign-key cascades, audit trail logging, and polymorphic report exports (`CSV`, `JSON`, `TXT`).

---

## Quick Start

```powershell
# 1. Install dependencies (if not already installed)
pip install -r requirements.txt

# 2. Launch the interactive forensic desktop dashboard
python main.py

# 3. Run the CLI OOP Milestones 1-5 demonstration
python main.py --demo

# 4. Run the full automated Pytest verification suite
python -m pytest -v

# 5. Optional: Import real aligned human portraits from a local Kaggle CelebA dataset
python scripts\import_celeba.py "D:\path\to\celeba_folder" --count 20

# 6. Regenerate UML / Architecture / Evaluation diagrams and final Word report
python scripts\generate_diagrams.py
python scripts\generate_report.py
```

### Default Demo Accounts
| Role Subclass | Username | Password | Capabilities |
|---|---|---|---|
| `Administrator` | `admin` | `admin123` | Full access: reconstruction, suspect records, analytics, user management, audit logs, record deletion |
| `Operator` | `operator` | `oper123` | Reconstruction, suspect enrollment & slicing, case status updates, analytics, CSV/JSON/TXT report export |
| `Witness` | `witness` | `witn123` | Restricted anonymized reconstruction canvas only (suspect names & dossiers shielded) |

---

## Architecture & OOP Milestones Fulfillment

| Milestone | Deliverable in This Repository |
|---|---|
| **Milestone 1 (Design & UML)** | [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md) & [docs/diagrams/uml_class_diagram.png](docs/diagrams/uml_class_diagram.png) |
| **Milestone 2 (Encapsulation & Abstraction)** | `cfis/models/user.py`, `criminal_record.py`, `facial_slice.py`, `composite.py`, `cfis/exceptions.py` |
| **Milestone 3 (Inheritance & Reusability)** | 4 shallow `ABC` hierarchies + Composition over Inheritance in `IdentificationEngine` |
| **Milestone 4 (Polymorphism & Extensibility)** | Runtime-swappable `BaseMatcher`, `BaseImageProcessor`, `BaseReportExporter`, and `User` RBAC dispatch |
| **Milestone 5 (Testing, Integrity & Report)** | `tests/` (14 Pytest tests), [docs/CSC8101_Final_Project_Report.docx](docs/CSC8101_Final_Project_Report.docx), [docs/PRESENTATION_GUIDE.md](docs/PRESENTATION_GUIDE.md) |

![CFIS Layered System Architecture](docs/diagrams/system_architecture.png)
