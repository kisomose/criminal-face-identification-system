# System Design & OOP Modelling Document (Milestone 1 & Milestone 2)

**Project Title:** Criminal Face Identification System (CFIS) with Object-Oriented Architecture  
**Author:** Kisomose Tonny (MSc. Computer Science 1:1, Uganda Christian University)  
**Course:** CSC8101 / CSC2105 — Object-Oriented Programming  

---

## 1. Domain Overview & Modelling Assumptions

The Criminal Face Identification System (CFIS) bridges subjective eyewitness memory recall with objective forensic criminal record retrieval when surveillance imagery is low-resolution, blurred, or incomplete.

### Key Modelling Assumptions
1. **Standardized Frontal Portraits:** Enrolled criminal suspect portraits are normalized to `300 x 360` RGB pixels so horizontal anatomical bands align consistently across suspects during composite assembly.
2. **Five Anatomical Facial Slices:** Each portrait is segmented into five non-overlapping horizontal slices: `hair_forehead` (0–25%), `eyes_eyebrows` (25–46%), `nose` (46–65%), `lips_mouth` (65–82%), and `jaw_chin` (82–100%).
3. **Witness Privacy Shield:** Eyewitnesses browse anonymized feature descriptions (`feature_label`) rather than raw suspect names or dossiers, preventing cognitive confirmation bias.
4. **Weighted Anatomical Matching:** Similarity scoring assigns higher discriminative weights to the eyes/eyebrows (0.30) and nose (0.22) than to jawline/chin (0.14), reflecting forensic facial identification findings.

---

## 2. Core Class Inventory (Attributes, Methods, Visibility)

| Class | Stereotype | Key Private / Protected Attributes | Key Public Methods |
|---|---|---|---|
| `User` | `<<abstract>>` | `- __user_id`, `- __username`, `- __full_name`, `- __password_hash`, `- __is_active` | `+ verify_password()`, `+ can_perform()`, `+ require_permission()`, `+ get_role()`*, `+ get_permissions()`*, `+ describe_role()`* |
| `Administrator` | Subclass of `User` | `- __clearance_level`, `- __department` | Overrides `get_role()`, `get_permissions()`, `describe_role()`, `get_dashboard_tabs()` |
| `Operator` | Subclass of `User` | `- __badge_number`, `- __station` | Overrides `get_role()`, `get_permissions()`, `describe_role()`, `get_dashboard_tabs()` |
| `Witness` | Subclass of `User` | `- __case_reference`, `- __is_anonymized` | Overrides `get_role()`, `get_permissions()`, `describe_role()`, `get_dashboard_tabs()` |
| `CriminalRecord` | Domain Entity | `- __criminal_id`, `- __full_name`, `- __age`, `- __case_status`, `- __slices` | `+ transition_status()`, `+ add_slice()`, `+ get_slice()`, `+ has_complete_slices()` |
| `FacialSlice` | Value / Entity | `- __slice_id`, `- __criminal_id`, `- __region`, `- __image_path`, `- __width`, `- __height` | `+ to_dict()`, read-only validated `@property` accessors |
| `FaceComposite` | Aggregate Root | `- __composite_id`, `- __created_by_user_id`, `- __selected_slices` | `+ set_slice()`, `+ get_selected_slices()`, `+ is_complete()`, `+ missing_regions()` |
| `MatchResult` | Result Entity | `- __criminal_id`, `- __overall_score`, `- __region_scores`, `- __confidence_tier` | `+ to_flat_dict()`, validated `0.0–100.0` score properties |
| `BaseImageProcessor` | `<<abstract>>` | `# _target_width`, `# _target_height`, `+ REGION_BANDS` | `+ slice_portrait()`*, `+ merge_slices()`*, `+ get_processor_name()`* |
| `ProportionalFacialSlicer` | Subclass | Inherits dimensions & bands | Crops 5 PNG strips and stacks selected slices |
| `EnhancedBlendedSlicer` | Subclass | `# _feather_pixels`, `# _contrast_factor` | Overrides `merge_slices()` with NumPy linear alpha seam feathering |
| `BaseMatcher` | `<<abstract>>` | `# _region_weights` (validated sum = 1.0) | `+ match()`, `+ score_region_slice()`*, `+ get_algorithm_name()`* |
| `SliceFeatureMatcher` | Subclass | Inherits weights | Combines normalized pixel MAE/cosine similarity with source-slice verification |
| `PixelHistogramMatcher` | Subclass | Inherits weights | Pure 32-bin RGB histogram intersection + spatial 4×2 grid moments |
| `HybridCompositeMatcher` | Subclass | `# _feature_alpha`, `# _feature_matcher`, `# _pixel_matcher` | Composes both matchers (`65% / 35%`) for balanced high-recall scoring |
| `BaseReportExporter` | `<<abstract>>` | Stateless contract | `+ export()`*, `+ get_format_name()`*, `+ get_file_extension()`* |
| `DatabaseManager` | Persistence | `- __db_path` | `+ save_user()`, `+ save_criminal_record()`, `+ save_composite_and_matches()`, `+ log_audit()` |
| `IdentificationEngine` | Service Facade | `# _db`, `# _processor`, `# _matcher` | `+ authenticate()`, `+ register_criminal_with_portrait()`, `+ build_and_match_composite()` |

---

## 3. UML Class Diagram & Relationship Analysis

![CFIS UML Class Diagram](diagrams/uml_class_diagram.png)

### Explanation of UML Relationship Types Used
1. **Inheritance (Generalization `—|>`):**
   - `User` ← `Administrator`, `Operator`, `Witness`
   - `BaseMatcher` ← `SliceFeatureMatcher`, `PixelHistogramMatcher`, `HybridCompositeMatcher`
   - `BaseImageProcessor` ← `ProportionalFacialSlicer` ← `EnhancedBlendedSlicer`
   - `BaseReportExporter` ← `CSVReportExporter`, `JSONReportExporter`, `TextSummaryExporter`
   - `CFISException` ← `ValidationError`, `AuthenticationError`, `AuthorizationError`, `IllegalStateTransitionError`, `ImageProcessingError`, `RecordNotFoundError`, `DatabaseError`
2. **Composition (`◆—>`, strict lifecycle ownership):**
   - `CriminalRecord` (`1`) `◆—>` `FacialSlice` (`0..5`): Facial slices derived from a suspect portrait cannot logically exist without their owning `CriminalRecord`. Deleting a `CriminalRecord` cascades in SQLite (`ON DELETE CASCADE`) and removes all owned `FacialSlice` rows.
   - `IdentificationEngine` (`1`) `◆—>` `DatabaseManager` (`1`), `BaseImageProcessor` (`1`), `BaseMatcher` (`1`).
3. **Aggregation (`◇—>`, shared reference without ownership):**
   - `FaceComposite` (`1`) `◇—>` `FacialSlice` (`1..5`): An eyewitness composite temporarily references slices belonging to one or more suspects. Deleting a `FaceComposite` never deletes the underlying `FacialSlice` records in the catalog.
4. **Association & Dependency (`-- >`):**
   - `BaseMatcher` depends on `FaceComposite` and `CriminalRecord` to produce (`1..*`) `MatchResult` objects.
   - `IdentificationEngine` authenticates `User` instances and invokes `BaseReportExporter` polymorphically.

---

## 4. Inheritance Design Risk & Mitigation (OOP Milestone 3)

### Potential Risk: Fragile Base Class Problem & Deep Inheritance Rigidity
When systems rely on deep multi-level inheritance trees (for example, making `IdentificationEngine` inherit from `DatabaseManager`, `FacialSlicer`, and `Matcher`), any internal change to a parent class can unexpectedly break unrelated subclasses, violate the **Liskov Substitution Principle (LSP)**, and create tight coupling that blocks runtime algorithm swapping.

### How CFIS Avoided This Risk
1. **Shallow Hierarchies:** Every inheritance tree in CFIS is restricted to at most 2 levels beneath an explicit Abstract Base Class (`ABC`).
2. **Composition over Inheritance:** `IdentificationEngine` and `HybridCompositeMatcher` use dependency injection and object composition (`self._db`, `self._processor`, `self._matcher`) instead of inheriting from persistence or processing classes.
3. **Strict Contracts via `@abstractmethod`:** Subclasses implement well-defined behavioral contracts (`get_permissions()`, `score_region_slice()`, `export()`), ensuring any subclass can substitute cleanly for its parent without side effects.

---

## 5. System Architecture & Relational Database Schema

![CFIS Layered System Architecture](diagrams/system_architecture.png)

![CFIS SQLite ERD Schema](diagrams/erd_schema.png)
