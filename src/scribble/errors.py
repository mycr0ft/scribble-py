"""Diagnostics.

Every error carries an optional source position so that the CLI can print ``line:col``
prefixes and tests can assert on stable message text.
"""

from __future__ import annotations

from .ast import Pos, format_pos


class ScribbleError(Exception):
    """Base class for every diagnostic this package raises."""

    kind = "error"

    def __init__(self, message: str, pos: Pos | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.pos = pos

    def __str__(self) -> str:
        if self.pos is None:
            return f"{self.kind}: {self.message}"
        return f"{format_pos(self.pos)}: {self.kind}: {self.message}"


class ParseError(ScribbleError):
    kind = "parse error"


class NameError_(ScribbleError):
    """Name resolution failure: an identifier does not refer to anything declared."""

    kind = "name error"


class WellFormednessError(ScribbleError):
    kind = "well-formedness error"


class ProjectionError(ScribbleError):
    kind = "projection error"


class UnsupportedError(ScribbleError):
    """Construct the language has, but this implementation does not handle yet."""

    kind = "unsupported"
