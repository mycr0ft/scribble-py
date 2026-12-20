"""Tests for the extended finite-state machine built from a local protocol."""

from __future__ import annotations

import pytest

import scribble
from scribble import ast
from scribble.efsm import Efsm, from_local, from_module


@pytest.fixture(scope="module")
def negotiation() -> ast.Module:
    return scribble.parse_file("examples/negotiation.scr")


@pytest.fixture(scope="module")
def multicast() -> ast.Module:
    return scribble.parse_file("examples/multicast.scr")


def test_buyer_machine_shape(negotiation: ast.Module) -> None:
    machine = from_module(negotiation, "Negotiation", "Buyer")
    assert len(machine.states) == 9
    assert len(machine.transitions) == 10
    assert machine.accepting() == ("Negotiation__Buyer_8",)
    assert machine.nondeterminism() == ()


def test_seller_machine_is_the_mirror_image(negotiation: ast.Module) -> None:
    buyer = from_module(negotiation, "Negotiation", "Buyer")
    seller = from_module(negotiation, "Negotiation", "Seller")
    assert len(buyer.states) == len(seller.states)
    assert len(buyer.transitions) == len(seller.transitions)
    assert ("recv", "quote", "Seller") in {(t.kind, t.label, t.peer) for t in buyer.transitions}
    assert ("send", "quote", "Buyer") in {(t.kind, t.label, t.peer) for t in seller.transitions}


def test_continue_edge_returns_to_the_loop_head(negotiation: ast.Module) -> None:
    machine = from_module(negotiation, "Negotiation", "Buyer")
    heads = [state.name for state in machine.states if state.name.endswith("_Round")]
    assert len(heads) == 1
    back_edges = [
        t
        for t in machine.transitions
        if t.target == heads[0] and t.kind == "tau" and t.source != machine.initial
    ]
    assert len(back_edges) == 1
    assert back_edges[0].source.endswith("_4")


def test_each_role_decides_once_at_its_own_choice(negotiation: ast.Module) -> None:
    """Decisions are the states where this role has more than one send available."""
    buyer = from_module(negotiation, "Negotiation", "Buyer")
    seller = from_module(negotiation, "Negotiation", "Seller")
    (buyer_decision,) = buyer.decisions()
    (seller_decision,) = seller.decisions()
    assert {t.label for t in buyer.outgoing(buyer_decision)} == {"accept", "counter"}
    assert {t.label for t in seller.outgoing(seller_decision)} == {"done", "sorry"}


def test_role_outside_the_loop_has_no_loop(multicast: ast.Module) -> None:
    watcher = from_module(multicast, "Broadcast", "Watcher")
    assert len(watcher.states) == 2
    assert [t.kind for t in watcher.transitions] == ["recv"]
    assert watcher.accepting()


def test_multicast_sender_has_one_send_per_recipient(multicast: ast.Module) -> None:
    sender = from_module(multicast, "Broadcast", "Src")
    announce = [t for t in sender.transitions if t.label == "announce"]
    assert [t.kind for t in announce] == ["send", "send"]
    assert {t.peer for t in announce} == {"One", "Two"}


def test_subprotocol_call_is_one_opaque_transition() -> None:
    module = scribble.parse_file("examples/auth.scr")
    server = from_module(module, "Delegating", "Server")
    calls = [t for t in server.transitions if t.kind == "call"]
    assert len(calls) == 1
    assert calls[0].label == "Login"


def test_reachability_covers_every_state(negotiation: ast.Module) -> None:
    for role in ("Buyer", "Seller"):
        machine = from_module(negotiation, "Negotiation", role)
        assert machine.reachable() == {state.name for state in machine.states}
        assert machine.nondeterminism() == ()


def test_duplicate_receive_labels_are_reported() -> None:
    """A hand-built protocol that a checker would reject still builds, and is flagged."""
    message = ast.Message(sig=ast.SigLit(op="m"))
    local = ast.LProtocolDecl(
        name="P__A",
        role="A",
        protocol_name="P",
        block=ast.LBlock(
            items=(
                ast.LChoice(
                    subject="A",
                    branches=(
                        ast.LBlock(items=(ast.LRecv(message=message, peer="B"),)),
                        ast.LBlock(items=(ast.LRecv(message=message, peer="B"),)),
                    ),
                ),
            )
        ),
    )
    machine = from_local(local)
    assert len(machine.nondeterminism()) == 1


def test_dot_rendering_names_the_edges(negotiation: ast.Module) -> None:
    machine = from_module(negotiation, "Negotiation", "Buyer")
    dot = machine.to_dot()
    assert dot.startswith("digraph Negotiation__Buyer {")
    assert 'label="?quote@Seller"' in dot
    assert 'label="!accept@Seller"' in dot
    assert 'label="tau"' in dot


def test_accepting_state_is_the_end_of_the_protocol(negotiation: ast.Module) -> None:
    machine = from_module(negotiation, "Negotiation", "Buyer")
    (final,) = machine.accepting()
    assert machine.state(final).accepting
    assert machine.outgoing(final) == ()


def test_machine_can_be_built_from_a_projection() -> None:
    module = scribble.parse_file("examples/rpc.scr")
    local = scribble.project(module, "RPC", "Client")
    direct = from_local(local)
    via_module = from_module(module, "RPC", "Client")
    assert isinstance(direct, Efsm)
    assert direct == via_module
