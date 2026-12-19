"""Tests for the pieces the language allows but this version treats specially."""

from __future__ import annotations

import pytest

import scribble
from scribble.errors import UnsupportedError


def test_single_branch_choice_parses_and_is_rejected(parse):
    module = parse(
        "module m; global protocol P(role A, role B) { choice at A { m() from A to B; } }"
    )
    assert any("at least two branches" in e.message for e in scribble.validate(module))


def test_empty_choice_branch_is_reported(parse):
    module = parse(
        "module m; global protocol P(role A, role B) {\n"
        "  choice at A {\n"
        "    one() from A to B;\n"
        "  } or {\n"
        "  }\n"
        "}"
    )
    assert any("is empty" in e.message for e in scribble.validate(module))


def test_wrap_and_disconnect_parse_but_do_not_project(parse):
    module = parse(
        "module m; global protocol P(role A, role B) {\n"
        "  m() from A to B;\n"
        "  wrap A to B;\n"
        "  disconnect A and B;\n"
        "  n() from A to B;\n"
        "}"
    )
    assert scribble.validate(module) == []
    local = scribble.project(module, "P", "A")
    labels = [i.message.label() for i in local.block.items if isinstance(i, scribble.LSend)]
    assert labels == ["m", "n"]


def test_do_cycle_raises_unsupported_when_projecting(parse):
    module = parse(
        "module m;\nglobal protocol Q(role X, role Y) { a() from X to Y; do Q(X, Y); }\n"
    )
    with pytest.raises(UnsupportedError):
        scribble.project(module, "Q", "X")


def test_nested_subprotocol_projection(parse):
    module = parse(
        "module m;\n"
        "global protocol Inner(role P, role Q) { i() from P to Q; }\n"
        "global protocol Middle(role M, role N) { do Inner(M, N); }\n"
        "global protocol Outer(role A, role B) { o() from A to B; do Middle(A, B); }\n"
    )
    assert scribble.validate(module) == []
    local = scribble.project(module, "Outer", "B")
    assert [type(i).__name__ for i in local.block.items] == ["LRecv", "LDo"]
    call = local.block.items[1]
    assert isinstance(call, scribble.LDo)
    assert call.role_args == ("A", "B")
