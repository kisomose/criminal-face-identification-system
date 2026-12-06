"""
SQLite DatabaseManager for the Criminal Face Identification System.

Demonstrates:
- Abstraction: Hides SQL schema, parameterized queries, and transaction
  handling behind clean domain-object persistence methods.
- Data Integrity: Enforces PRIMARY KEY, UNIQUE, FOREIGN KEY (ON DELETE CASCADE),
  and CHECK constraints in SQLite alongside domain model validations.
- Polymorphic User Hydration: Reconstructs the appropriate User subclass
  (Administrator, Operator, Witness) from persisted role and JSON metadata.
"""

from datetime import datetime
import json
import os
import sqlite3

from cfis.exceptions import DatabaseError, RecordNotFoundError, ValidationError
from cfis.models.composite import FaceComposite, MatchResult
from cfis.models.criminal_record import CriminalRecord
from cfis.models.enums import FacialRegion
from cfis.models.facial_slice import FacialSlice
from cfis.models.user import Administrator, Operator, User, Witness


class DatabaseManager:
    """Manages SQLite persistence for users, criminal records, slices, composites, and audits."""

    def __init__(self, db_path):
        if not isinstance(db_path, str) or not db_path.strip():
            raise ValidationError("Database path must be a non-empty string.")
        self.__db_path = db_path.strip()
        if self.__db_path != ":memory:":
            parent_dir = os.path.dirname(self.__db_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
        self._initialize_schema()

    @property
    def db_path(self):
        """Return the configured SQLite database file path."""
        return self.__db_path

    def _connect(self):
        """Create a SQLite connection with foreign-key enforcement enabled."""
        try:
            conn = sqlite3.connect(self.__db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            return conn
        except sqlite3.Error as exc:
            raise DatabaseError("Could not connect to database: {0}".format(exc))

    def _initialize_schema(self):
        """Create relational tables with integrity constraints if not present."""
        schema_sql = """
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Administrator', 'Operator', 'Witness')),
            password_hash TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            metadata_json TEXT NOT NULL DEFAULT '{}'
        );

        CREATE TABLE IF NOT EXISTS criminal_records (
            criminal_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            alias TEXT NOT NULL DEFAULT 'None',
            age INTEGER NOT NULL CHECK(age >= 12 AND age <= 120),
            gender TEXT NOT NULL,
            crime_category TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            case_status TEXT NOT NULL,
            portrait_path TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS facial_slices (
            slice_id TEXT PRIMARY KEY,
            criminal_id TEXT NOT NULL,
            region TEXT NOT NULL,
            image_path TEXT NOT NULL,
            width INTEGER NOT NULL CHECK(width > 0),
            height INTEGER NOT NULL CHECK(height > 0),
            y_start_ratio REAL NOT NULL,
            y_end_ratio REAL NOT NULL,
            feature_label TEXT NOT NULL,
            UNIQUE(criminal_id, region),
            FOREIGN KEY (criminal_id) REFERENCES criminal_records(criminal_id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS composites (
            composite_id TEXT PRIMARY KEY,
            created_by_user_id TEXT NOT NULL,
            case_reference TEXT NOT NULL,
            selected_slices_json TEXT NOT NULL,
            merged_image_path TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (created_by_user_id) REFERENCES users(user_id)
        );

        CREATE TABLE IF NOT EXISTS match_history (
            match_id INTEGER PRIMARY KEY AUTOINCREMENT,
            composite_id TEXT NOT NULL,
            criminal_id TEXT NOT NULL,
            overall_score REAL NOT NULL CHECK(overall_score >= 0.0 AND overall_score <= 100.0),
            matcher_name TEXT NOT NULL,
            region_scores_json TEXT NOT NULL,
            matched_at TEXT NOT NULL,
            FOREIGN KEY (composite_id) REFERENCES composites(composite_id)
                ON DELETE CASCADE,
            FOREIGN KEY (criminal_id) REFERENCES criminal_records(criminal_id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            username TEXT NOT NULL,
            role TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT NOT NULL
        );
        """
        try:
            with self._connect() as conn:
                conn.executescript(schema_sql)
        except sqlite3.Error as exc:
            raise DatabaseError("Schema initialization failed: {0}".format(exc))

    # ---- User Persistence ----

    def save_user(self, user):
        """Insert or update a User subclass instance."""
        if not isinstance(user, User):
            raise ValidationError("Expected a User subclass instance.")
        meta_json = json.dumps(user.get_role_metadata())
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO users (
                        user_id, username, full_name, role,
                        password_hash, is_active, metadata_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET
                        username = excluded.username,
                        full_name = excluded.full_name,
                        role = excluded.role,
                        password_hash = excluded.password_hash,
                        is_active = excluded.is_active,
                        metadata_json = excluded.metadata_json
                    """,
                    (
                        user.user_id,
                        user.username,
                        user.full_name,
                        user.get_role(),
                        user.password_hash,
                        1 if user.is_active else 0,
                        meta_json,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise ValidationError("Duplicate or invalid user record: {0}".format(exc))
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to save user: {0}".format(exc))

    @staticmethod
    def _row_to_user(row):
        """Polymorphically instantiate the exact User subclass from a DB row."""
        meta = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
        role = row["role"]
        common = {
            "user_id": row["user_id"],
            "username": row["username"],
            "full_name": row["full_name"],
            "password_hash": row["password_hash"],
            "is_active": bool(row["is_active"]),
        }
        if role == "Administrator":
            return Administrator(
                clearance_level=int(meta.get("clearance_level", 5)),
                department=meta.get("department", "Forensic IT Command"),
                **common
            )
        if role == "Operator":
            return Operator(
                badge_number=meta.get("badge_number", "OP-1001"),
                station=meta.get("station", "Central Investigation Unit"),
                **common
            )
        if role == "Witness":
            return Witness(
                case_reference=meta.get("case_reference", "CASE-2026-001"),
                is_anonymized=bool(meta.get("is_anonymized", True)),
                **common
            )
        raise DatabaseError("Unknown persisted user role: {0}".format(role))

    def get_user_by_username(self, username):
        """Retrieve a User subclass by login username, or None if absent."""
        normalized = str(username).strip().lower()
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM users WHERE username = ?",
                    (normalized,),
                ).fetchone()
                return self._row_to_user(row) if row else None
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to query user: {0}".format(exc))

    def list_users(self):
        """Return all registered users as polymorphic User subclass instances."""
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT * FROM users ORDER BY user_id ASC"
                ).fetchall()
                return [self._row_to_user(r) for r in rows]
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to list users: {0}".format(exc))

    # ---- CriminalRecord & FacialSlice Persistence ----

    def save_criminal_record(self, record):
        """Persist a CriminalRecord and all of its composed FacialSlice objects."""
        if not isinstance(record, CriminalRecord):
            raise ValidationError("Expected a CriminalRecord instance.")
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO criminal_records (
                        criminal_id, full_name, alias, age, gender,
                        crime_category, risk_level, case_status,
                        portrait_path, notes, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(criminal_id) DO UPDATE SET
                        full_name = excluded.full_name,
                        alias = excluded.alias,
                        age = excluded.age,
                        gender = excluded.gender,
                        crime_category = excluded.crime_category,
                        risk_level = excluded.risk_level,
                        case_status = excluded.case_status,
                        portrait_path = excluded.portrait_path,
                        notes = excluded.notes
                    """,
                    (
                        record.criminal_id,
                        record.full_name,
                        record.alias,
                        record.age,
                        record.gender,
                        record.crime_category,
                        record.risk_level.value,
                        record.case_status.value,
                        record.portrait_path,
                        record.notes,
                        record.created_at,
                    ),
                )

                for facial_slice in record.get_all_slices().values():
                    conn.execute(
                        """
                        INSERT INTO facial_slices (
                            slice_id, criminal_id, region, image_path,
                            width, height, y_start_ratio, y_end_ratio,
                            feature_label
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(slice_id) DO UPDATE SET
                            image_path = excluded.image_path,
                            width = excluded.width,
                            height = excluded.height,
                            y_start_ratio = excluded.y_start_ratio,
                            y_end_ratio = excluded.y_end_ratio,
                            feature_label = excluded.feature_label
                        """,
                        (
                            facial_slice.slice_id,
                            facial_slice.criminal_id,
                            facial_slice.region.value,
                            facial_slice.image_path,
                            facial_slice.width,
                            facial_slice.height,
                            facial_slice.y_start_ratio,
                            facial_slice.y_end_ratio,
                            facial_slice.feature_label,
                        ),
                    )
        except sqlite3.IntegrityError as exc:
            raise ValidationError(
                "Integrity violation saving criminal record: {0}".format(exc)
            )
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to save criminal record: {0}".format(exc))

    def _hydrate_record(self, conn, row):
        """Construct a CriminalRecord and attach all owned FacialSlice rows."""
        record = CriminalRecord(
            criminal_id=row["criminal_id"],
            full_name=row["full_name"],
            alias=row["alias"],
            age=int(row["age"]),
            gender=row["gender"],
            crime_category=row["crime_category"],
            risk_level=row["risk_level"],
            case_status=row["case_status"],
            portrait_path=row["portrait_path"],
            notes=row["notes"],
            created_at=row["created_at"],
        )
        slice_rows = conn.execute(
            "SELECT * FROM facial_slices WHERE criminal_id = ?",
            (record.criminal_id,),
        ).fetchall()
        for s_row in slice_rows:
            record.add_slice(self._row_to_slice(s_row))
        return record

    @staticmethod
    def _row_to_slice(row):
        return FacialSlice(
            slice_id=row["slice_id"],
            criminal_id=row["criminal_id"],
            region=row["region"],
            image_path=row["image_path"],
            width=int(row["width"]),
            height=int(row["height"]),
            y_start_ratio=float(row["y_start_ratio"]),
            y_end_ratio=float(row["y_end_ratio"]),
            feature_label=row["feature_label"],
        )

    def get_criminal_record(self, criminal_id):
        """Fetch one CriminalRecord by ID, raising RecordNotFoundError if absent."""
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM criminal_records WHERE criminal_id = ?",
                    (criminal_id,),
                ).fetchone()
                if not row:
                    raise RecordNotFoundError(
                        "Criminal record '{0}' not found.".format(criminal_id)
                    )
                return self._hydrate_record(conn, row)
        except RecordNotFoundError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to load criminal record: {0}".format(exc))

    def list_criminal_records(self, search_query=""):
        """Return all CriminalRecord objects optionally filtered by search text."""
        try:
            with self._connect() as conn:
                if search_query and search_query.strip():
                    pattern = "%{0}%".format(search_query.strip())
                    rows = conn.execute(
                        """
                        SELECT * FROM criminal_records
                        WHERE criminal_id LIKE ?
                           OR full_name LIKE ?
                           OR alias LIKE ?
                           OR crime_category LIKE ?
                        ORDER BY criminal_id ASC
                        """,
                        (pattern, pattern, pattern, pattern),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM criminal_records ORDER BY criminal_id ASC"
                    ).fetchall()
                return [self._hydrate_record(conn, r) for r in rows]
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to list criminal records: {0}".format(exc))

    def delete_criminal_record(self, criminal_id):
        """Delete a criminal record (cascades automatically to owned facial_slices)."""
        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    "DELETE FROM criminal_records WHERE criminal_id = ?",
                    (criminal_id,),
                )
                if cursor.rowcount == 0:
                    raise RecordNotFoundError(
                        "Cannot delete: criminal record '{0}' does not exist.".format(
                            criminal_id
                        )
                    )
        except RecordNotFoundError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to delete criminal record: {0}".format(exc))

    def list_slices_by_region(self, region):
        """Return all persisted FacialSlice objects for a specific FacialRegion."""
        reg = FacialRegion.from_value(region)
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT * FROM facial_slices
                    WHERE region = ?
                    ORDER BY slice_id ASC
                    """,
                    (reg.value,),
                ).fetchall()
                return [self._row_to_slice(r) for r in rows]
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to list slices by region: {0}".format(exc))

    # ---- Composites, Match History & Audit Logs ----

    def save_composite_and_matches(self, composite, match_results):
        """Persist a reconstructed FaceComposite along with top match scores."""
        if not isinstance(composite, FaceComposite):
            raise ValidationError("Expected a FaceComposite instance.")

        selected_map = {
            reg.value: slc.slice_id
            for reg, slc in composite.get_selected_slices().items()
        }
        now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO composites (
                        composite_id, created_by_user_id, case_reference,
                        selected_slices_json, merged_image_path, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        composite.composite_id,
                        composite.created_by_user_id,
                        composite.case_reference,
                        json.dumps(selected_map),
                        composite.merged_image_path,
                        composite.created_at,
                    ),
                )
                for res in match_results[:5]:
                    if isinstance(res, MatchResult):
                        reg_json = json.dumps(
                            {r.value: val for r, val in res.region_scores.items()}
                        )
                        conn.execute(
                            """
                            INSERT INTO match_history (
                                composite_id, criminal_id, overall_score,
                                matcher_name, region_scores_json, matched_at
                            )
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                composite.composite_id,
                                res.criminal_id,
                                res.overall_score,
                                res.matcher_name,
                                reg_json,
                                now_ts,
                            ),
                        )
        except sqlite3.Error as exc:
            raise DatabaseError(
                "Failed to save composite and match history: {0}".format(exc)
            )

    def log_audit(self, username, role, action, details):
        """Record an immutable audit entry for compliance and accountability."""
        now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO audit_logs (timestamp, username, role, action, details)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (now_ts, str(username), str(role), str(action), str(details)),
                )
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to write audit log: {0}".format(exc))

    def list_audit_logs(self, limit=50):
        """Return recent audit log rows as a list of dictionaries."""
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT log_id, timestamp, username, role, action, details
                    FROM audit_logs
                    ORDER BY log_id DESC
                    LIMIT ?
                    """,
                    (int(limit),),
                ).fetchall()
                return [dict(r) for r in rows]
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to read audit logs: {0}".format(exc))

    def get_statistics(self):
        """Return high-level counts of persisted entities for dashboard KPIs."""
        try:
            with self._connect() as conn:
                users_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                criminals_cnt = conn.execute(
                    "SELECT COUNT(*) FROM criminal_records"
                ).fetchone()[0]
                slices_cnt = conn.execute(
                    "SELECT COUNT(*) FROM facial_slices"
                ).fetchone()[0]
                composites_cnt = conn.execute(
                    "SELECT COUNT(*) FROM composites"
                ).fetchone()[0]
                matches_cnt = conn.execute(
                    "SELECT COUNT(*) FROM match_history"
                ).fetchone()[0]
                return {
                    "users": int(users_cnt),
                    "criminals": int(criminals_cnt),
                    "slices": int(slices_cnt),
                    "composites": int(composites_cnt),
                    "matches": int(matches_cnt),
                }
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to compute DB statistics: {0}".format(exc))
