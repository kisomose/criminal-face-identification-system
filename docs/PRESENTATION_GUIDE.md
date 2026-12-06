# CFIS Presentation & Viva Defense Guide (OOP Milestone 5)

**Presenter:** Kisomose Tonny (MSc. Computer Science 1:1)  
**Project:** Criminal Face Identification System (CFIS) with Object-Oriented Architecture  
**Recommended Duration:** 10–12 Minutes (Slides + Live Software Demo)

---

## Suggested Slide-by-Slide Outline

| Slide | Title | Time | Talking Points |
|---|---|---|---|
| 1 | Title & Problem Statement | 1 min | Introduce low-quality surveillance footage & verbal sketch bottleneck in law enforcement; introduce CFIS bridging eyewitness memory with algorithmic record retrieval. |
| 2 | Objectives & Tech Stack | 1 min | Python 3, OOP architecture, Tkinter GUI, Pillow + NumPy facial slicing/blending, Pandas similarity matrices, Matplotlib analytics, SQLite3, Pytest. |
| 3 | Milestone 1: UML Class Diagram | 2 min | Walk through `diagrams/uml_class_diagram.png`. Point out **Inheritance** (`User`, `BaseMatcher`), **Composition** (`CriminalRecord ◆-> FacialSlice 1..5`), and **Aggregation** (`FaceComposite ◇-> FacialSlice 1..5`). |
| 4 | Milestone 2: Encapsulation & Abstraction | 1.5 min | Show private attributes (`__password_hash`, `__case_status`), PBKDF2 password hashing, `@property` validation guards (negative age, empty name, out-of-range scores), and `ABC` interfaces. |
| 5 | Milestone 3: Inheritance & Design Risk | 1.5 min | Show how `Administrator`, `Operator`, and `Witness` reuse `User` authentication/validation. Explain how **Composition over Inheritance** in `IdentificationEngine` avoids the Fragile Base Class risk. |
| 6 | Milestone 4: Polymorphism & Extensibility | 1.5 min | Show runtime swapping of `SliceFeatureMatcher`, `PixelHistogramMatcher`, and `HybridCompositeMatcher` + polymorphic exporters (`CSV`, `JSON`, `TXT`). Mention Open/Closed Principle extensibility. |
| 7 | Live System Demo | 2.5 min | Launch `python main.py`: (1) Login as **Witness** -> show restricted 1-tab anonymized view -> assemble face; (2) Switch to **Operator** -> align slices -> run match showing **99.5% CRITICAL MATCH** -> show Tab 3 Matplotlib Heatmap -> attempt an illegal `CaseStatus` transition to show Data Integrity guard! |
| 8 | Milestone 5: Testing, Evaluation & Conclusion | 1 min | Show `pytest -v` (all unit & E2E tests green), show `diagrams/evaluation_results.png` benchmark across 5/5, 4/5, and 3/5 recall scenarios, and conclude. |

---

## Quick Live Demo Commands

```powershell
# 1. Launch Interactive Forensic Desktop Dashboard
python main.py

# 2. Run CLI OOP Milestones 1-5 Demonstration
python main.py --demo

# 3. Execute Full Pytest Suite
python -m pytest -v

# 4. Verify Zero f-Strings Across Codebase
python scripts\verify_no_fstrings.py
```

## Likely Examiner Questions & Crisp Answers
1. **Why use Composition between `CriminalRecord` and `FacialSlice`, but Aggregation between `FaceComposite` and `FacialSlice`?**  
   *Answer:* A `FacialSlice` is cropped from a specific suspect portrait; if that `CriminalRecord` is deleted, its slices lose ownership and are cascade-deleted (Composition). By contrast, a `FaceComposite` only borrows references to slices selected by a witness; deleting a composite must leave the suspect slices intact in the database (Aggregation).
2. **How do you prevent an eyewitness from being biased by suspect names?**  
   *Answer:* Through RBAC polymorphism: `Witness.get_permissions()` omits `ActionPermission.VIEW_CRIMINAL_RECORDS`, so the GUI displays only anonymized feature labels during assembly and shields suspect dossiers behind an Operator Review notice.
3. **What happens if an operator tries to archive an open case directly or mark a suspect IDENTIFIED with a 20% score?**  
   *Answer:* `CriminalRecord.transition_status()` enforces `ALLOWED_CASE_TRANSITIONS` and a minimum 50% confidence check, raising `IllegalStateTransitionError` or `ValidationError` so database integrity is never corrupted.
