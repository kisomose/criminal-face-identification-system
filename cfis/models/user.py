"""
Role-based User inheritance hierarchy for CFIS.

Implements:
- Encapsulation: private attributes (__user_id, __username, __full_name,
  __password_hash, __is_active) with controlled property getters/setters and
  strict input validation.
- Abstraction: User(ABC) exposes a clean interface for authentication and
  authorization while hiding password hashing internals.
- Inheritance: Administrator, Operator, and Witness inherit shared identity
  and security logic from User.
- Polymorphism: Every subclass implements role-specific get_role(),
  get_permissions(), describe_role(), and get_dashboard_tabs() uniformly.
"""

from abc import ABC, abstractmethod
import hashlib
import hmac
import re

from cfis.exceptions import AuthorizationError, ValidationError
from cfis.models.enums import ActionPermission


class User(ABC):
    """Abstract base class representing an authenticated participant in CFIS."""

    _USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
    _HASH_SALT = b"cfis_ucu_oop_salt_v1"

    def __init__(
        self,
        user_id,
        username,
        full_name,
        password=None,
        password_hash=None,
        is_active=True,
    ):
        """
        Initialize a User instance with validated identity attributes.

        Args:
            user_id (str): Unique user identifier (e.g., 'USR-001').
            username (str): Login username (3-32 alphanumeric/._- chars).
            full_name (str): Full display name of the user.
            password (str, optional): Plaintext password to hash securely.
            password_hash (str, optional): Existing hex password hash (for DB load).
            is_active (bool): Whether the account is active.
        """
        self.__user_id = self._validate_non_empty(user_id, "user_id")
        self.__username = self._validate_username(username)
        self.__full_name = self._validate_non_empty(full_name, "full_name")
        self.__is_active = bool(is_active)

        if password_hash is not None:
            self.__password_hash = self._validate_non_empty(
                password_hash, "password_hash"
            )
        elif password is not None:
            self.__password_hash = self._hash_password(password)
        else:
            raise ValidationError(
                "Either a plaintext password or a password_hash must be provided."
            )

    @staticmethod
    def _validate_non_empty(value, field_name):
        """Validate that a string field is non-empty after stripping whitespace."""
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(
                "Field '{0}' must be a non-empty string.".format(field_name)
            )
        return value.strip()

    @classmethod
    def _validate_username(cls, username):
        """Validate username format constraints."""
        cleaned = cls._validate_non_empty(username, "username")
        if not cls._USERNAME_PATTERN.match(cleaned):
            raise ValidationError(
                "Username '{0}' must be 3-32 characters (letters, digits, _, ., -).".format(
                    cleaned
                )
            )
        return cleaned.lower()

    @classmethod
    def _hash_password(cls, password):
        """Derive a PBKDF2-HMAC-SHA256 hash from a validated plaintext password."""
        if not isinstance(password, str) or len(password) < 6:
            raise ValidationError(
                "Password must be a string with at least 6 characters."
            )
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            cls._HASH_SALT,
            100000,
        )
        return digest.hex()

    # ---- Encapsulated Properties ----

    @property
    def user_id(self):
        """Return the immutable unique user identifier."""
        return self.__user_id

    @property
    def username(self):
        """Return the normalized login username."""
        return self.__username

    @property
    def full_name(self):
        """Return the user's full name."""
        return self.__full_name

    @full_name.setter
    def full_name(self, value):
        """Update the user's full name after validation."""
        self.__full_name = self._validate_non_empty(value, "full_name")

    @property
    def password_hash(self):
        """Return the stored password hash for persistence."""
        return self.__password_hash

    @property
    def is_active(self):
        """Return whether the user account is currently active."""
        return self.__is_active

    def set_active(self, active):
        """Enable or disable the user account."""
        if not isinstance(active, bool):
            raise ValidationError("Account active flag must be a boolean.")
        self.__is_active = active

    def verify_password(self, candidate_password):
        """Verify a candidate plaintext password using constant-time comparison."""
        if not isinstance(candidate_password, str) or not candidate_password:
            return False
        candidate_digest = hashlib.pbkdf2_hmac(
            "sha256",
            candidate_password.encode("utf-8"),
            self._HASH_SALT,
            100000,
        ).hex()
        return hmac.compare_digest(self.__password_hash, candidate_digest)

    def change_password(self, old_password, new_password):
        """Update the password after verifying the current password."""
        if not self.verify_password(old_password):
            raise ValidationError("Current password verification failed.")
        self.__password_hash = self._hash_password(new_password)

    # ---- Polymorphic Contract (Abstract Methods) ----

    @abstractmethod
    def get_role(self):
        """Return the canonical role name string."""

    @abstractmethod
    def get_permissions(self):
        """Return the set of ActionPermission items granted to this role."""

    @abstractmethod
    def describe_role(self):
        """Return a human-readable summary of this user's responsibilities."""

    @abstractmethod
    def get_dashboard_tabs(self):
        """Return the list of UI tabs accessible to this user role."""

    @abstractmethod
    def get_role_metadata(self):
        """Return role-specific metadata dictionary for database serialization."""

    # ---- Shared Behavioral Methods ----

    def can_perform(self, permission):
        """Check whether this user is active and authorized for the given action."""
        if not self.__is_active:
            return False
        return permission in self.get_permissions()

    def require_permission(self, permission):
        """Enforce authorization and raise AuthorizationError if denied."""
        if not self.can_perform(permission):
            raise AuthorizationError(
                "User '{0}' with role '{1}' is not permitted to perform '{2}'.".format(
                    self.__username,
                    self.get_role(),
                    permission.value,
                )
            )

    def to_summary_dict(self):
        """Return a safe public dictionary representation (excludes password hash)."""
        return {
            "user_id": self.__user_id,
            "username": self.__username,
            "full_name": self.__full_name,
            "role": self.get_role(),
            "is_active": self.__is_active,
            "permissions": sorted([p.value for p in self.get_permissions()]),
            "metadata": self.get_role_metadata(),
        }

    def __repr__(self):
        return "{0}(user_id='{1}', username='{2}', role='{3}')".format(
            self.__class__.__name__,
            self.__user_id,
            self.__username,
            self.get_role(),
        )


class Administrator(User):
    """
    System administrator with full control over user accounts, criminal records,
    facial slicing, matching analytics, and audit logs.
    """

    def __init__(
        self,
        user_id,
        username,
        full_name,
        password=None,
        password_hash=None,
        is_active=True,
        clearance_level=5,
        department="Forensic IT Command",
    ):
        super().__init__(
            user_id=user_id,
            username=username,
            full_name=full_name,
            password=password,
            password_hash=password_hash,
            is_active=is_active,
        )
        self.__clearance_level = self._validate_clearance(clearance_level)
        self.__department = self._validate_non_empty(department, "department")

    @staticmethod
    def _validate_clearance(level):
        if not isinstance(level, int) or level < 1 or level > 5:
            raise ValidationError("Clearance level must be an integer between 1 and 5.")
        return level

    @property
    def clearance_level(self):
        """Return the administrator security clearance level (1-5)."""
        return self.__clearance_level

    @property
    def department(self):
        """Return the administrator's law enforcement department."""
        return self.__department

    def get_role(self):
        return "Administrator"

    def get_permissions(self):
        return set(ActionPermission)

    def describe_role(self):
        return (
            "Administrator {0} (Clearance L{1}, {2}): Full oversight of user "
            "management, suspect enrollment, facial slicing, matching, and audits."
        ).format(self.full_name, self.__clearance_level, self.__department)

    def get_dashboard_tabs(self):
        return ["reconstruction", "records", "analytics", "admin"]

    def get_role_metadata(self):
        return {
            "clearance_level": self.__clearance_level,
            "department": self.__department,
        }


class Operator(User):
    """
    Forensic investigation operator who registers suspect photos, runs facial
    slicing, assists witnesses on the composite canvas, and executes matching.
    """

    def __init__(
        self,
        user_id,
        username,
        full_name,
        password=None,
        password_hash=None,
        is_active=True,
        badge_number="OP-1001",
        station="Central Investigation Unit",
    ):
        super().__init__(
            user_id=user_id,
            username=username,
            full_name=full_name,
            password=password,
            password_hash=password_hash,
            is_active=is_active,
        )
        self.__badge_number = self._validate_non_empty(badge_number, "badge_number")
        self.__station = self._validate_non_empty(station, "station")

    @property
    def badge_number(self):
        """Return the forensic operator's official badge number."""
        return self.__badge_number

    @property
    def station(self):
        """Return the operator's assigned station."""
        return self.__station

    def get_role(self):
        return "Operator"

    def get_permissions(self):
        return {
            ActionPermission.REGISTER_CRIMINAL,
            ActionPermission.EDIT_CRIMINAL,
            ActionPermission.SLICE_PORTRAIT,
            ActionPermission.VIEW_CRIMINAL_RECORDS,
            ActionPermission.ASSEMBLE_COMPOSITE,
            ActionPermission.RUN_MATCHING,
            ActionPermission.EXPORT_REPORTS,
            ActionPermission.VIEW_ANALYTICS,
        }

    def describe_role(self):
        return (
            "Operator {0} (Badge {1}, {2}): Manages suspect records, facial "
            "slicing, witness reconstruction sessions, and similarity matching."
        ).format(self.full_name, self.__badge_number, self.__station)

    def get_dashboard_tabs(self):
        return ["reconstruction", "records", "analytics"]

    def get_role_metadata(self):
        return {
            "badge_number": self.__badge_number,
            "station": self.__station,
        }


class Witness(User):
    """
    Restricted eyewitness participant who browses anonymized facial slices on
    the interactive reconstruction canvas without direct access to suspect records.
    """

    def __init__(
        self,
        user_id,
        username,
        full_name,
        password=None,
        password_hash=None,
        is_active=True,
        case_reference="CASE-2026-001",
        is_anonymized=True,
    ):
        super().__init__(
            user_id=user_id,
            username=username,
            full_name=full_name,
            password=password,
            password_hash=password_hash,
            is_active=is_active,
        )
        self.__case_reference = self._validate_non_empty(
            case_reference, "case_reference"
        )
        self.__is_anonymized = bool(is_anonymized)

    @property
    def case_reference(self):
        """Return the linked investigation case reference number."""
        return self.__case_reference

    @property
    def is_anonymized(self):
        """Return whether suspect identities are shielded from this witness."""
        return self.__is_anonymized

    def get_role(self):
        return "Witness"

    def get_permissions(self):
        return {
            ActionPermission.ASSEMBLE_COMPOSITE,
            ActionPermission.RUN_MATCHING,
        }

    def describe_role(self):
        mode = "Anonymized" if self.__is_anonymized else "Standard"
        return (
            "Witness {0} (Case {1}, {2} Session): Interactive facial composite "
            "reconstruction from memory without direct suspect dossier access."
        ).format(self.full_name, self.__case_reference, mode)

    def get_dashboard_tabs(self):
        return ["reconstruction"]

    def get_role_metadata(self):
        return {
            "case_reference": self.__case_reference,
            "is_anonymized": self.__is_anonymized,
        }
