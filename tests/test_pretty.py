"""Pretty-printing and round-trip tests."""

from __future__ import annotations

import pytest

import scribble
from scribble import pretty

EXAMPLES = ["negotiation.scr", "rpc.scr", "auth.scr", "multicast.scr"]


@pytest.mark.parametrize("name", EXAMPLES)
def test_round_trip_is_idempotent(example, name):
    module = example(name)
    once = pretty.module_text(module)
    twice = pretty.module_text(scribble.parse(once))
    assert once == twice


@pytest.mark.parametrize("name", EXAMPLES)
def test_rendered_module_revalidates(example, name):
    module = example(name)
    assert scribble.validate(scribble.parse(pretty.module_text(module))) == []


def test_local_protocol_rendering(example):
    module = example("negotiation.scr")
    local = scribble.project(module, "Negotiation", "Seller")
    text = pretty.local_protocol(local)
    assert text.startswith("local protocol Negotiation__Seller(role Seller) {")
    assert "choice at Buyer {" in text
    assert "rec Round {" in text
    assert "continue Round;" in text


def test_global_rendering_keeps_modifiers_and_params(parse):
    module = parse(
        "module m; aux explicit global protocol P<data D, sig S>(role A, role B) {\n"
        "  m(D) from A to B;\n"
        "}"
    )
    text = pretty.module_text(module)
    assert "aux explicit global protocol P<data D, sig S>(role A, role B) {" in text
