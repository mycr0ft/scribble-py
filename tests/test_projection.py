"""Projection tests."""

from __future__ import annotations

import pytest

import scribble
from scribble.errors import ProjectionError


def test_negotiation_buyer(example):
    module = example("negotiation.scr")
    local = scribble.project(module, "Negotiation", "Buyer")
    assert local.name == "Negotiation__Buyer"
    rec = local.block.items[0]
    assert isinstance(rec, scribble.LRecursion)
    assert rec.var == "Round"
    inner = rec.block.items
    assert isinstance(inner[0], scribble.LRecv)
    assert inner[0].peer == "Seller"
    assert inner[0].message.label() == "quote"
    choice = inner[1]
    assert isinstance(choice, scribble.LChoice)
    assert choice.subject == "Buyer"
    accept, counter = choice.branches
    assert isinstance(accept.items[0], scribble.LSend)
    assert accept.items[0].peer == "Seller"
    assert accept.items[0].message.label() == "accept"
    assert isinstance(counter.items[0], scribble.LSend)
    assert counter.items[0].message.label() == "counter"
    assert isinstance(counter.items[1], scribble.LContinue)


def test_negotiation_seller_sees_choice_as_receives(example):
    module = example("negotiation.scr")
    local = scribble.project(module, "Negotiation", "Seller")
    rec = local.block.items[0]
    assert isinstance(rec, scribble.LRecursion)
    assert isinstance(rec.block.items[0], scribble.LSend)
    choice = rec.block.items[1]
    assert isinstance(choice, scribble.LChoice)
    assert choice.subject == "Buyer"
    # The seller does not decide: both branches are receives from the buyer.
    for branch in choice.branches:
        assert isinstance(branch.items[0], scribble.LRecv)
        assert branch.items[0].peer == "Buyer"


def test_multicast_sender_emits_one_send_per_recipient(example):
    module = example("multicast.scr")
    local = scribble.project(module, "Broadcast", "Src")
    sends = [i for i in local.block.items if isinstance(i, scribble.LSend)]
    assert [s.peer for s in sends] == ["One", "Two", "Watcher"]
    assert [s.message.label() for s in sends] == ["announce", "announce", "close"]


def test_multicast_receiver_gets_one_receive(example):
    module = example("multicast.scr")
    local = scribble.project(module, "Broadcast", "One")
    first = local.block.items[0]
    assert isinstance(first, scribble.LRecv)
    assert first.peer == "Src"
    assert first.message.label() == "announce"


def test_role_outside_loop_has_no_recursion(example):
    module = example("multicast.scr")
    local = scribble.project(module, "Broadcast", "Watcher")
    kinds = [type(i).__name__ for i in local.block.items]
    assert kinds == ["LRecv"]
    assert isinstance(local.block.items[0], scribble.LRecv)
    assert local.block.items[0].message.label() == "close"


def test_subprotocol_call_only_for_participating_roles(example):
    module = example("auth.scr")
    client = scribble.project(module, "Delegating", "Client")
    server = scribble.project(module, "Delegating", "Server")
    idp = scribble.project(module, "Delegating", "IdP")
    assert not any(isinstance(i, scribble.LDo) for i in client.block.items)
    assert [type(i).__name__ for i in server.block.items] == ["LRecv", "LDo", "LSend"]
    assert [type(i).__name__ for i in idp.block.items] == ["LDo"]


def test_subprotocol_call_carries_role_arguments(example):
    module = example("auth.scr")
    idp = scribble.project(module, "Delegating", "IdP")
    call = idp.block.items[0]
    assert isinstance(call, scribble.LDo)
    assert call.role_args == ("Server", "IdP")


def test_recursion_variable_names_are_preserved(example):
    module = example("rpc.scr")
    for role in ("Client", "Server"):
        local = scribble.project(module, "RPC", role)
        rec = local.block.items[0]
        assert isinstance(rec, scribble.LRecursion)
        assert rec.var == "Loop"


def test_all_roles_project_for_every_example(example):
    for name in ("negotiation.scr", "rpc.scr", "auth.scr", "multicast.scr"):
        module = example(name)
        for proto in module.protocols:
            locals_ = scribble.project_all(module, proto)
            assert len(locals_) == len(proto.header.role_names)


def test_projection_requires_declared_role(example):
    module = example("negotiation.scr")
    with pytest.raises(ProjectionError):
        scribble.project(module, "Negotiation", "Nobody")


def test_unobservable_branch_is_a_projection_error(parse):
    module = parse(
        "module m; global protocol P(role A, role B, role C) {\n"
        "  choice at A {\n"
        "    one() from A to C;\n"
        "  } or {\n"
        "    two() from B to C;\n"
        "  }\n"
        "}"
    )
    with pytest.raises(ProjectionError):
        scribble.project(module, "P", "C")
