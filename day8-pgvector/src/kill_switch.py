"""Emergency control for enabling or disabling AI execution."""

from threading import Lock


class AIExecutionDisabledError(RuntimeError):
    """Raised when AI execution has been disabled."""


_enabled = True
_lock = Lock()


def set_ai_enabled(enabled: bool) -> None:
    """Enable or disable AI execution at runtime."""
    global _enabled

    with _lock:
        _enabled = enabled


def is_ai_enabled() -> bool:
    """Return the current AI execution state."""
    with _lock:
        return _enabled


def require_ai_enabled() -> None:
    """Stop execution when the emergency kill switch is active."""
    if not is_ai_enabled():
        raise AIExecutionDisabledError(
            "AI execution is temporarily disabled by the emergency kill switch."
        )
