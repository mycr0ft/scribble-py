"""Parser: Scribble source text to an AST.

The parser is Lark (LALR) driving the grammar in ``_grammar.lark``. Positions are
propagated so every node knows its source line and column.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

from lark import Lark, Token, Transformer, v_args
from lark.exceptions import UnexpectedInput

from . import ast
from .errors import ParseError

_GRAMMAR = Path(__file__).with_name("_grammar.lark").read_text(encoding="utf-8")
_PARSER = Lark(_GRAMMAR, parser="lalr", start="start", propagate_positions=True)


def _str(token: object) -> str:
    return str(token)


def _unquote(token: object) -> str:
    text = str(token)
    if len(text) >= 2 and text.startswith('"') and text.endswith('"'):
        text = text[1:-1]
    return text


def _pos(meta: Any) -> ast.Pos | None:
    line = getattr(meta, "line", None)
    column = getattr(meta, "column", None)
    if line is None or column is None:
        return None
    return (int(line), int(column))


@v_args(meta=True)
class _ToAst(Transformer[Any, Any]):
    # ---------------------------------------------------------------- module

    def start(self, meta: Any, children: Sequence[Any]) -> Any:
        return children[0]

    def qname(self, meta: Any, children: Sequence[Any]) -> ast.QualifiedName:
        return ast.QualifiedName(tuple(_str(c) for c in children))

    def module(self, meta: Any, children: Sequence[Any]) -> ast.Module:
        name = children[0]
        rest = list(children[1:])
        imports = tuple(c for c in rest if isinstance(c, ast.ImportDecl))
        data = tuple(c for c in rest if isinstance(c, ast.DataDecl))
        sigs = tuple(c for c in rest if isinstance(c, ast.SigDecl))
        protos = tuple(c for c in rest if isinstance(c, ast.GProtocolDecl))
        return ast.Module(name, imports, data, sigs, protos, _pos(meta))

    def import_decl(self, meta: Any, children: Sequence[Any]) -> ast.ImportDecl:
        module = children[0]
        alias = _str(children[1]) if len(children) > 1 else None
        return ast.ImportDecl(module, alias, _pos(meta))

    def data_decl(self, meta: Any, children: Sequence[Any]) -> ast.DataDecl:
        schema, ext_name, ext_source, alias = children
        return ast.DataDecl(
            _str(alias), _str(schema), _unquote(ext_name), _unquote(ext_source), _pos(meta)
        )

    def sig_decl(self, meta: Any, children: Sequence[Any]) -> ast.SigDecl:
        schema, ext_name, ext_source, alias = children
        return ast.SigDecl(
            _str(alias), _str(schema), _unquote(ext_name), _unquote(ext_source), _pos(meta)
        )

    # ------------------------------------------------------------- protocols

    def mods_aux_explicit(self, meta: Any, children: Sequence[Any]) -> tuple[str, ...]:
        return ("aux", "explicit")

    def mods_aux(self, meta: Any, children: Sequence[Any]) -> tuple[str, ...]:
        return ("aux",)

    def mods_explicit(self, meta: Any, children: Sequence[Any]) -> tuple[str, ...]:
        return ("explicit",)

    def dataparam(self, meta: Any, children: Sequence[Any]) -> ast.Param:
        return ast.Param("data", _str(children[0]), _pos(meta))

    def sigparam(self, meta: Any, children: Sequence[Any]) -> ast.Param:
        return ast.Param("sig", _str(children[0]), _pos(meta))

    def role_decl(self, meta: Any, children: Sequence[Any]) -> ast.RoleDecl:
        return ast.RoleDecl(_str(children[0]), _pos(meta))

    def role_decls(self, meta: Any, children: Sequence[Any]) -> tuple[ast.RoleDecl, ...]:
        return tuple(children)

    def param_decls(self, meta: Any, children: Sequence[Any]) -> tuple[ast.Param, ...]:
        return tuple(children)

    def proto_decl(self, meta: Any, children: Sequence[Any]) -> ast.GProtocolDecl:
        rest = list(children)
        mods: tuple[str, ...] = ()
        if rest and isinstance(rest[0], tuple) and all(isinstance(x, str) for x in rest[0]):
            mods = tuple(rest.pop(0))
        name = _str(rest.pop(0))
        params: tuple[ast.Param, ...] = ()
        if rest and isinstance(rest[0], tuple) and all(isinstance(x, ast.Param) for x in rest[0]):
            params = tuple(rest.pop(0))
        roles = tuple(rest.pop(0))
        block = rest.pop(0)
        header = ast.GProtoHeader(name, params, roles, _pos(meta))
        return ast.GProtocolDecl(header, block, mods, _pos(meta))

    # ----------------------------------------------------------------- blocks

    def gblock(self, meta: Any, children: Sequence[Any]) -> ast.GBlock:
        return ast.GBlock(tuple(children), _pos(meta))

    def ginteraction(self, meta: Any, children: Sequence[Any]) -> Any:
        return children[0]

    def nonproto_decl(self, meta: Any, children: Sequence[Any]) -> Any:
        return children[0]

    # --------------------------------------------------------------- messages

    def payelem(self, meta: Any, children: Sequence[Any]) -> ast.PayElem:
        name: ast.QualifiedName = children[0]
        if len(children) > 1:
            return ast.PayElem("delegation", name, _str(children[1]), _pos(meta))
        kind = "simple" if name.is_simple else "qualified"
        return ast.PayElem(kind, name, None, _pos(meta))

    def payelems(self, meta: Any, children: Sequence[Any]) -> tuple[ast.PayElem, ...]:
        return tuple(children)

    def sig_lit(self, meta: Any, children: Sequence[Any]) -> ast.SigLit:
        rest = list(children)
        op: str | None = None
        if rest and isinstance(rest[0], Token):
            op = _str(rest.pop(0))
        elems: tuple[ast.PayElem, ...] = ()
        if rest and isinstance(rest[0], tuple):
            elems = tuple(rest.pop(0))
        return ast.SigLit(op, elems, _pos(meta))

    def message(self, meta: Any, children: Sequence[Any]) -> ast.Message:
        child = children[0]
        if isinstance(child, ast.SigLit):
            return ast.Message(sig=child, pos=_pos(meta))
        return ast.Message(name=ast.QualifiedName((_str(child),)), pos=_pos(meta))

    # ------------------------------------------------------------ interactions

    def msg_transfer(self, meta: Any, children: Sequence[Any]) -> ast.GMsgTransfer:
        message = children[0]
        src = _str(children[1])
        dests = tuple(_str(c) for c in children[2:])
        return ast.GMsgTransfer(message, src, dests, _pos(meta))

    def choice(self, meta: Any, children: Sequence[Any]) -> ast.GChoice:
        subject = _str(children[0])
        return ast.GChoice(subject, tuple(children[1:]), _pos(meta))

    def recursion(self, meta: Any, children: Sequence[Any]) -> ast.GRecursion:
        return ast.GRecursion(_str(children[0]), children[1], _pos(meta))

    def continue_(self, meta: Any, children: Sequence[Any]) -> ast.GContinue:
        return ast.GContinue(_str(children[0]), _pos(meta))

    def nonrole_args(self, meta: Any, children: Sequence[Any]) -> tuple[ast.Arg, ...]:
        return tuple(children)

    def arg(self, meta: Any, children: Sequence[Any]) -> ast.Arg:
        return children[0]  # type: ignore[no-any-return]

    def role_args(self, meta: Any, children: Sequence[Any]) -> tuple[str, ...]:
        return tuple(_str(c) for c in children)

    def do_(self, meta: Any, children: Sequence[Any]) -> ast.GDo:
        proto = children[0]
        nonrole = children[1] if len(children) > 1 and isinstance(children[1], tuple) else ()
        role = children[2] if len(children) > 2 else children[1]
        return ast.GDo(proto, tuple(nonrole), tuple(role), _pos(meta))

    def connect(self, meta: Any, children: Sequence[Any]) -> ast.GConnect:
        rest = list(children)
        if len(rest) == 2:
            # "connect P to Q;" with the implicit empty signature
            return ast.GConnect(
                ast.Message(sig=ast.SigLit(None, ()), pos=_pos(meta)),
                _str(rest[0]),
                _str(rest[1]),
                _pos(meta),
            )
        message = rest[0]
        return ast.GConnect(message, _str(rest[1]), _str(rest[2]), _pos(meta))

    def disconnect(self, meta: Any, children: Sequence[Any]) -> ast.GDisconnect:
        return ast.GDisconnect(_str(children[0]), _str(children[1]), _pos(meta))

    def wrap(self, meta: Any, children: Sequence[Any]) -> ast.GWrap:
        return ast.GWrap(_str(children[0]), _str(children[1]), _pos(meta))


_TRANSFORMER = _ToAst()

RESERVED = frozenset(
    [
        "module",
        "import",
        "data",
        "sig",
        "type",
        "protocol",
        "as",
        "global",
        "local",
        "explicit",
        "aux",
        "role",
        "self",
        "from",
        "to",
        "connect",
        "wrap",
        "disconnect",
        "and",
        "choice",
        "at",
        "or",
        "rec",
        "continue",
        "do",
    ]
)


def _iter_identifiers(module: ast.Module) -> Iterator[tuple[str, ast.Pos | None]]:
    """Yield every identifier in a module with the position it was declared at."""
    yield from ((part, module.pos) for part in module.name.parts)
    for imp in module.imports:
        yield from ((part, imp.pos) for part in imp.module.parts)
        if imp.alias:
            yield (imp.alias, imp.pos)
    for alias in (d.name for d in module.data_decls):
        yield (alias, None)
    for alias_sig in (s.name for s in module.sig_decls):
        yield (alias_sig, None)
    for proto in module.protocols:
        yield (proto.header.name, proto.header.pos)
        for param in proto.header.params:
            yield (param.name, param.pos)
        for role in proto.header.roles:
            yield (role.name, role.pos)
        for node in ast.iter_gnodes(proto.block):
            if isinstance(node, (ast.GMsgTransfer, ast.GConnect)):
                yield (node.src, node.pos)
                dests = node.dests if isinstance(node, ast.GMsgTransfer) else (node.dest,)
                yield from ((dest, node.pos) for dest in dests)
                yield from _message_identifiers(node.message)
            elif isinstance(node, (ast.GDisconnect,)):
                yield (node.left, node.pos)
                yield (node.right, node.pos)
            elif isinstance(node, ast.GWrap):
                yield (node.src, node.pos)
                yield (node.dest, node.pos)
            elif isinstance(node, ast.GChoice):
                yield (node.subject, node.pos)
            elif isinstance(node, (ast.GRecursion, ast.GContinue)):
                yield (node.var, node.pos)
            elif isinstance(node, ast.GDo):
                yield from ((part, node.pos) for part in node.proto.parts)
                yield from ((role, node.pos) for role in node.role_args)
                for arg in node.nonrole_args:
                    if isinstance(arg, ast.QualifiedName):
                        yield from ((part, node.pos) for part in arg.parts)
                    else:
                        yield from _message_identifiers(ast.Message(sig=arg, pos=node.pos))


def _message_identifiers(message: ast.Message) -> Iterator[tuple[str, ast.Pos | None]]:
    if message.name is not None:
        yield from ((part, message.pos) for part in message.name.parts)
    if message.sig is not None:
        if message.sig.op is not None:
            yield (message.sig.op, message.sig.pos)
        for elem in message.sig.elems:
            yield from ((part, elem.pos) for part in elem.name.parts)
            if elem.target is not None:
                yield (elem.target, elem.pos)


def _check_reserved(module: ast.Module) -> None:
    for name, pos in _iter_identifiers(module):
        if name in RESERVED:
            raise ParseError(f"{name} is a reserved word and cannot be used as a name", pos)


def parse(text: str, *, source: str = "<string>") -> ast.Module:
    """Parse Scribble source into a :class:`scribble.ast.Module`."""
    try:
        tree = _PARSER.parse(text)
    except UnexpectedInput as exc:
        pos: ast.Pos | None = None
        if getattr(exc, "line", None) is not None and getattr(exc, "column", None) is not None:
            pos = (int(exc.line), int(exc.column))
        where = source
        raise ParseError(
            f"{where}: {exc.get_context(text) if hasattr(exc, 'get_context') else exc}", pos
        ) from exc
    module: ast.Module = _TRANSFORMER.transform(tree)
    _check_reserved(module)
    return module


def parse_file(path: str | Path) -> ast.Module:
    p = Path(path)
    return parse(p.read_text(encoding="utf-8"), source=str(p))
