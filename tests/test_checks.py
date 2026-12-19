"""Well-formedness and name-resolution tests."""

from __future__ import annotations

import pytest

import scribble

VALID_EXAMPLES = ["negotiation.scr", "rpc.scr", "auth.scr", "multicast.scr"]


def messages(errors) -> list[str]:
    return [e.message for e in errors]


@pytest.mark.parametrize("name", VALID_EXAMPLES)
def test_examples_are_valid(example, name):
    module = example(name)
    assert scribble.validate(module) == []


def test_duplicate_role(parse):
    module = parse("module m; global protocol P(role A, role A) { }")
    assert any("duplicate role" in m for m in messages(scribble.validate(module)))


def test_undeclared_role_used(parse):
    module = parse("module m; global protocol P(role A, role B) { m() from A to C; }")
    assert any("role C is not declared" in m for m in messages(scribble.validate(module)))


def test_message_to_self(parse):
    module = parse("module m; global protocol P(role A, role B) { m() from A to A; }")
    assert any("to itself" in m for m in messages(scribble.validate(module)))


def test_duplicate_recipient(parse):
    module = parse("module m; global protocol P(role A, role B) { m() from A to B, B; }")
    assert any("duplicated recipient" in m for m in messages(scribble.validate(module)))


def test_undeclared_payload_name(parse):
    module = parse("module m; global protocol P(role A, role B) { m(Nope) from A to B; }")
    assert any("neither a declared data type" in m for m in messages(scribble.validate(module)))


def test_undeclared_signature_parameter(parse):
    module = parse("module m; global protocol P(role A, role B) { Nope from A to B; }")
    assert any("neither a signature parameter" in m for m in messages(scribble.validate(module)))


def test_choice_branch_must_start_with_subject(parse):
    module = parse(
        "module m; global protocol P(role A, role B, role C) {\n"
        "  choice at A {\n"
        "    one() from B to C;\n"
        "  } or {\n"
        "    two() from A to B;\n"
        "  }\n"
        "}"
    )
    assert any(
        "does not start with a message from A" in m for m in messages(scribble.validate(module))
    )


def test_choice_labels_must_differ(parse):
    module = parse(
        "module m; global protocol P(role A, role B) {\n"
        "  choice at A {\n"
        "    same() from A to B;\n"
        "  } or {\n"
        "    same() from A to B;\n"
        "  }\n"
        "}"
    )
    assert any("same message label" in m for m in messages(scribble.validate(module)))


def test_choice_needs_two_branches(parse):
    module = parse(
        "module m; global protocol P(role A, role B) { choice at A { m() from A to B; } }"
    )
    assert any("at least two branches" in m for m in messages(scribble.validate(module)))


def test_continue_outside_rec(parse):
    module = parse("module m; global protocol P(role A, role B) { continue Nope; }")
    assert any("outside its rec block" in m for m in messages(scribble.validate(module)))


def test_do_unknown_protocol(parse):
    module = parse("module m; global protocol P(role A, role B) { do Nope(A, B); }")
    assert any("unknown protocol Nope" in m for m in messages(scribble.validate(module)))


def test_do_arity_mismatch(parse):
    module = parse(
        "module m;\n"
        "global protocol Q(role X, role Y) { a() from X to Y; }\n"
        "global protocol P(role A) { do Q(A); }\n"
    )
    assert any("role arguments" in m for m in messages(scribble.validate(module)))


def test_do_cycle_rejected(parse):
    module = parse("module m;\nglobal protocol Q(role X, role Y) { do Q(X, Y); }\n")
    assert any("do cycle" in m for m in messages(scribble.validate(module)))
