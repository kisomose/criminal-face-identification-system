"""
Custom exception hierarchy for the Criminal Face Identification System.

Demonstrates structured error management and inheritance in exception design
so that calling layers can handle domain-specific failures cleanly.
"""


class CFISException(Exception):
    """Base exception for all Criminal Face Identification System errors."""

    def __init__(self, message, error_code="CFIS_ERROR"):
        """
        Initialize the base system exception.

        Args:
            message (str): Human-readable description of the error.
            error_code (str): Machine-readable domain error identifier.
        """
        super().__init__(message)
        self._error_code = error_code
        self._message = str(message)

    @property
    def error_code(self):
        """Return the machine-readable error code."""
        return self._error_code

    @property
    def message(self):
        """Return the human-readable error message."""
        return self._message

    def __str__(self):
        """Return a formatted error string without f-string syntax."""
        return "[{0}] {1}".format(self._error_code, self._message)


class ValidationError(CFISException):
    """Raised when input data violates domain validation or integrity rules."""

    def __init__(self, message):
        super().__init__(message, error_code="VALIDATION_ERROR")


class AuthenticationError(CFISException):
    """Raised when user credentials fail authentication."""

    def __init__(self, message):
        super().__init__(message, error_code="AUTHENTICATION_ERROR")


class AuthorizationError(CFISException):
    """Raised when a user attempts an action outside their role permissions."""

    def __init__(self, message):
        super().__init__(message, error_code="AUTHORIZATION_ERROR")


class IllegalStateTransitionError(CFISException):
    """Raised when a case status transition violates domain lifecycle rules."""

    def __init__(self, message):
        super().__init__(message, error_code="ILLEGAL_STATE_TRANSITION")


class ImageProcessingError(CFISException):
    """Raised when portrait loading, slicing, or merging fails."""

    def __init__(self, message):
        super().__init__(message, error_code="IMAGE_PROCESSING_ERROR")


class RecordNotFoundError(CFISException):
    """Raised when a requested criminal record, user, or slice does not exist."""

    def __init__(self, message):
        super().__init__(message, error_code="RECORD_NOT_FOUND")


class DatabaseError(CFISException):
    """Raised when a database transaction or persistence operation fails."""

    def __init__(self, message):
        super().__init__(message, error_code="DATABASE_ERROR")
