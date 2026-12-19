"""Parser tests."""

from __future__ import annotations

import pytest

import scribble
from scribble.errors import ParseError


def test_minimal_module(parse):
    module = parse("module m;")
    assert str(module.name) == "m"
    assert module.protocols == ()


def test_dotted_module_name(parse):
    module = parse("module a.b.m;")
    assert module.name.parts == ("a", "b", "m")


def test_import_with_alias(parse):
    module = parse("module m; import other.mod as om;")
    assert len(module.imports) == 1
    assert str(module.imports[0].module) == "other.mod"
    assert module.imports[0].alias == "om"


def test_data_and_sig_decls(parse):
    module = parse(
        "module m;\n"
        'data <schema> "urn:example:int" from "lib://ints" as Int;\n'
        'sig <schema> "urn:example:req" from "lib://sigs" as Req;\n'
    )
    assert module.data_decls[0].name == "Int"
    assert module.data_decls[0].ext_source == "lib://ints"
    assert module.sig_decls[0].name == "Req"


def test_protocol_header(parse):
    module = parse("module m; global protocol P<data A, sig S>(role Buyer, role Seller) { }")
    proto = module.protocols[0]
    assert proto.name == "P"
    assert [p.kind for p in proto.header.params] == ["data", "sig"]
    assert proto.header.role_names == ("Buyer", "Seller")


def test_message_transfer_and_multicast(parse):
    module = parse(
        "module m; global protocol P(role A, role B, role C) {\n  hello(Int) from A to B, C;\n}"
    )
    node = module.protocols[0].block.items[0]
    assert isinstance(node, scribble.GMsgTransfer)
    assert node.src == "A"
    assert node.dests == ("B", "C")
    assert node.is_multicast
    assert node.message.label() == "hello"


def test_empty_signature(parse):
    module = parse("module m; global protocol P(role A, role B) { ping() from A to B; }")
    node = module.protocols[0].block.items[0]
    assert isinstance(node, scribble.GMsgTransfer)
    assert node.message.sig is not None
    assert node.message.sig.op == "ping"
    assert node.message.sig.elems == ()


def test_bare_message_name(parse):
    module = parse("module m; global protocol P<sig S>(role A, role B) { S from A to B; }")
    node = module.protocols[0].block.items[0]
    assert isinstance(node, scribble.GMsgTransfer)
    assert node.message.sig is None
    assert node.message.name is not None
    assert node.message.name.last == "S"


def test_payload_elements(parse):
    module = parse(
        "module m; global protocol P<data D>(role A, role B) {\n"
        "  msg(D, o.a.Type, Sub@B) from A to B;\n"
        "}"
    )
    node = module.protocols[0].block.items[0]
    assert isinstance(node, scribble.GMsgTransfer)
    elems = node.message.sig.elems
    assert [e.kind for e in elems] == ["simple", "qualified", "delegation"]
    assert elems[1].name.parts == ("o", "a", "Type")
    assert elems[2].target == "B"


def test_choice_and_recursion(parse):
    module = parse(
        "module m; global protocol P(role A, role B) {\n"
        "  rec Loop {\n"
        "    choice at A {\n"
        "      yes() from A to B;\n"
        "    } or {\n"
        "      no() from A to B;\n"
        "    }\n"
        "    continue Loop;\n"
        "  }\n"
        "}"
    )
    block = module.protocols[0].block
    rec = block.items[0]
    assert isinstance(rec, scribble.GRecursion)
    assert rec.var == "Loop"
    assert isinstance(rec.block.items[0], scribble.GChoice)
    assert len(rec.block.items[0].branches) == 2
    assert isinstance(rec.block.items[1], scribble.GContinue)


def test_connect_disconnect_wrap(parse):
    module = parse(
        "module m; global protocol P(role A, role B) {\n"
        "  connect A to B;\n"
        "  disconnect A and B;\n"
        "  wrap A to B;\n"
        "}"
    )
    items = module.protocols[0].block.items
    assert isinstance(items[0], scribble.GConnect)
    assert str(items[0].message) == "()"
    assert isinstance(items[1], scribble.GDisconnect)
    assert isinstance(items[2], scribble.GWrap)


def test_do_with_arguments(parse):
    module = parse(
        "module m;\n"
        "global protocol Q<data D>(role X, role Y) { a(D) from X to Y; }\n"
        "global protocol P(role A, role B) { do Q<Int>(A, B); }\n"
    )
    node = module.protocols[1].block.items[0]
    assert isinstance(node, scribble.GDo)
    assert str(node.proto) == "Q"
    assert len(node.nonrole_args) == 1
    assert node.role_args == ("A", "B")


def test_comments_are_ignored(parse):
    module = parse(
        "module m; // trailing\n"
        "/* block\n comment */\n"
        "global protocol P(role A, role B) { m() from A to B; }"
    )
    assert module.protocol_names == ("P",)


def test_keywords_are_reserved(parse):
    with pytest.raises(ParseError):
        parse("module m; global protocol P(role choice, role B) { }")


def test_parse_error_reports_position(parse):
    with pytest.raises(ParseError) as excinfo:
        parse("module m; global protocol P(role A, role B) { m() from A to ; }")
    assert excinfo.value.pos is not None
    assert excinfo.value.pos[0] == 1
