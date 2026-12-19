"""Tests that the prose and the code still agree.

The documentation quotes diagnostic messages verbatim and states the projection rules as
numbered equations. Both are easy to drift: rename a message in ``checks.py`` and the docs
page silently starts lying. These tests fail at the point of drift rather than at the point
where a reader notices.

Source messages are compared after normalisation, because a message assembled from an
f-string is split across lines and interleaved with quotes; collapsing everything that is
not alphanumeric makes the comparison about words rather than about formatting.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import scribble.checks
import scribble.projection

ROOT = Path(__file__).resolve().parent.parent
CHECKS_SOURCE = (ROOT / "src" / "scribble" / "checks.py").read_text(encoding="utf-8")
CHECKS_DOC = (ROOT / "docs" / "internals" / "checks.md").read_text(encoding="utf-8")


def normalise(text: str) -> str:
    # A message split across adjacent f-strings reads "... but the " + f"protocol declares";
    # dropping the string prefixes keeps the words adjacent for comparison.
    text = re.sub(r'\b(?:r?f|f)"', '"', text)
    return " ".join(re.sub(r"[^A-Za-z0-9]+", " ", text).split())


NORM_SOURCE = normalise(CHECKS_SOURCE)
NORM_DOC = normalise(CHECKS_DOC)

# Every diagnostic that the checks page quotes, as it reads to a user. A fragment must
# survive in both the source (modulo formatting) and the prose.
MESSAGE_FRAGMENTS = [
    "duplicate protocol name",
    "uses the reserved",
    "do cycle",
    "duplicate role",
    "duplicate parameter",
    "declared both as a role and as a parameter",
    "is not declared by this protocol",
    "sent from",
    "duplicated recipient",
    "neither a signature parameter nor a declared signature",
    "neither a declared data type nor a data parameter",
    "delegation of unknown protocol",
    "delegation target role",
    "does not start with a message from",
    "same message label",
    "at least two branches",
    "already in scope",
    "outside its rec block",
    "do refers to unknown protocol",
    "role arguments but the protocol declares",
    "duplicated role argument",
]

# Quoted in the page with the substituted values of a concrete file, so there is no single
# literal in the source to match against.
DOC_ONLY_FRAGMENTS = [
    "branch 2 of choice at A is empty",
    "duplicate role A in protocol P",
    "name R is declared both as a role and as a parameter",
]


@pytest.mark.parametrize("fragment", MESSAGE_FRAGMENTS)
def test_documented_message_exists_in_source(fragment: str) -> None:
    needle = normalise(fragment)
    assert needle in NORM_SOURCE, f"checks.py no longer emits {fragment!r}"
    assert needle in NORM_DOC, f"docs/internals/checks.md no longer quotes {fragment!r}"


@pytest.mark.parametrize("fragment", DOC_ONLY_FRAGMENTS)
def test_documented_message_appears_in_the_page(fragment: str) -> None:
    assert normalise(fragment) in NORM_DOC


def test_projection_docstring_states_the_rules() -> None:
    doc = scribble.projection.__doc__ or ""
    for tag in ("P1", "P2", "P3", "P4"):
        assert f"tag{{{tag}}}" in doc, f"projection.py docstring lost rule {tag}"


def test_checks_docstring_states_the_choice_rule() -> None:
    doc = scribble.checks.__doc__ or ""
    assert "tag{C1}" in doc


def test_projection_page_states_the_rules() -> None:
    page = (ROOT / "docs" / "internals" / "projection.md").read_text(encoding="utf-8")
    for tag in ("P1", "P2", "P3", "P5"):
        assert f"tag{{{tag}}}" in page, f"docs/internals/projection.md lost rule {tag}"


def test_docstrings_are_raw_strings_when_they_contain_latex() -> None:
    """A non-raw docstring with a backslash is a warning today and an error later."""
    for module in (scribble.checks, scribble.projection):
        doc = module.__doc__ or ""
        assert "\\(" in doc, f"{module.__name__} docstring lost its maths"
        source = Path(module.__file__).read_text(encoding="utf-8")
        assert 'r"""' in source[:600], f"{module.__name__} docstring is not a raw string"
