"""Project-specific exception types."""

from typing import Any, Dict, Optional


class SGError(Exception):
    """A structured error with a stable code and optional details."""

    def __init__(
        self,
        code: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        recoverable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}
        self.recoverable = recoverable

    def __repr__(self) -> str:
        return f"SGError(code={self.code!r}, message={self.message!r})"
