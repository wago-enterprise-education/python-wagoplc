"""
All library exceptions.
"""

class WAGOPlcError(Exception):
    """Base class for WAGO PLC related errors."""

class NotDefinedError(WAGOPlcError):
    """Raised when a variable in a task function is not defined in IO mapping."""

class WatchdogTimeoutError(WAGOPlcError):
    """Throw when task cycle exceeds maximum allowed time."""

class NonExistingIOError(WAGOPlcError):
    """Throw when a not existing IO is trying to be reached."""

class InvalidConfigError(WAGOPlcError):
    """Throw when an invalid configuration was given."""
