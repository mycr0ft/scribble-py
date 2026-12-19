"""Abstract syntax for Scribble protocols.

Two layers live here. The ``G*`` nodes are the global protocols a user writes. The
``L*`` nodes are local protocols, which the projection pass derives from a global
protocol for a single role. Both layers share the message and name nodes.

Every node carries an optional ``pos`` of ``(line, column)`` so diagnostics can point at
source, and every node is a frozen dataclass so that ASTs can be compared and hashed.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from dataclasses import field as dc_field

Pos = tuple[int, int]


# --------------------------------------------------------------------------- names


@dataclass(frozen=True)
class QualifiedName:
    """A possibly dotted name, e.g. ``P`` or ``a.b.c``."""

    parts: tuple[str, ...]

    @property
    def last(self) -> str:
        return self.parts[-1]

    @property
    def is_simple(self) -> bool:
        return len(self.parts) == 1

    def __str__(self) -> str:
        return ".".join(self.parts)


def qname(text: str) -> QualifiedName:
    return QualifiedName(tuple(text.split(".")))


@dataclass(frozen=True)
class Param:
    kind: str  # "data" or "sig"
    name: str
    pos: Pos | None = None


@dataclass(frozen=True)
class RoleDecl:
    name: str
    pos: Pos | None = None


# ------------------------------------------------------------------------ messages


@dataclass(frozen=True)
class PayElem:
    """One payload element.

    ``kind`` is ``"delegation"`` (``Proto@Role``), ``"qualified"`` (a dotted data type
    such as ``o.a.B``), or ``"simple"`` (a bare name that may be a data type or a data
    parameter, which only name resolution can decide).
    """

    kind: str
    name: QualifiedName
    target: str | None = None
    pos: Pos | None = None


@dataclass(frozen=True)
class SigLit:
    """A message signature literal such as ``req(Int, String)`` or ``()``."""

    op: str | None
    elems: tuple[PayElem, ...] = ()
    pos: Pos | None = None

    def label(self) -> str:
        return self.op if self.op is not None else ""

    def __str__(self) -> str:
        args = ", ".join(str(e.name) + (f"@{e.target}" if e.target else "") for e in self.elems)
        return f"{self.op or ''}({args})"


@dataclass(frozen=True)
class Message:
    """A message in an interaction.

    Either a signature literal, or a bare name that refers to a message signature alias
    or a signature parameter. Which one it is gets decided by name resolution.
    """

    sig: SigLit | None = None
    name: QualifiedName | None = None
    pos: Pos | None = None

    def label(self) -> str:
        """The label used to distinguish branches, i.e. the operator name."""
        if self.sig is not None:
            return self.sig.label()
        return self.name.last if self.name is not None else ""

    def payload(self) -> tuple[PayElem, ...]:
        return self.sig.elems if self.sig is not None else ()

    def __str__(self) -> str:
        if self.sig is not None:
            return str(self.sig)
        return str(self.name)


# ------------------------------------------------------------------------ modules


@dataclass(frozen=True)
class DataDecl:
    name: str
    schema: str
    ext_name: str
    ext_source: str
    pos: Pos | None = None


@dataclass(frozen=True)
class SigDecl:
    name: str
    schema: str
    ext_name: str
    ext_source: str
    pos: Pos | None = None


@dataclass(frozen=True)
class ImportDecl:
    module: QualifiedName
    alias: str | None = None
    pos: Pos | None = None


# ------------------------------------------------------------------ global nodes


@dataclass(frozen=True)
class GMsgTransfer:
    message: Message
    src: str
    dests: tuple[str, ...]
    pos: Pos | None = None

    @property
    def is_multicast(self) -> bool:
        return len(self.dests) > 1


@dataclass(frozen=True)
class GConnect:
    message: Message
    src: str
    dest: str
    pos: Pos | None = None


@dataclass(frozen=True)
class GDisconnect:
    left: str
    right: str
    pos: Pos | None = None


@dataclass(frozen=True)
class GWrap:
    src: str
    dest: str
    pos: Pos | None = None


@dataclass(frozen=True)
class GChoice:
    subject: str
    branches: tuple[GBlock, ...]
    pos: Pos | None = None


@dataclass(frozen=True)
class GRecursion:
    var: str
    block: GBlock
    pos: Pos | None = None


@dataclass(frozen=True)
class GContinue:
    var: str
    pos: Pos | None = None


Arg = SigLit | QualifiedName


@dataclass(frozen=True)
class GDo:
    proto: QualifiedName
    nonrole_args: tuple[Arg, ...] = ()
    role_args: tuple[str, ...] = ()
    pos: Pos | None = None


GNode = GMsgTransfer | GConnect | GDisconnect | GWrap | GChoice | GRecursion | GContinue | GDo


@dataclass(frozen=True)
class GBlock:
    items: tuple[GNode, ...] = ()
    pos: Pos | None = None

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self) -> Iterator[GNode]:
        return iter(self.items)


@dataclass(frozen=True)
class GProtoHeader:
    name: str
    params: tuple[Param, ...] = ()
    roles: tuple[RoleDecl, ...] = ()
    pos: Pos | None = None

    @property
    def role_names(self) -> tuple[str, ...]:
        return tuple(r.name for r in self.roles)


@dataclass(frozen=True)
class GProtocolDecl:
    header: GProtoHeader
    block: GBlock
    mods: tuple[str, ...] = ()
    pos: Pos | None = None

    @property
    def name(self) -> str:
        return self.header.name


@dataclass(frozen=True)
class Module:
    name: QualifiedName
    imports: tuple[ImportDecl, ...] = ()
    data_decls: tuple[DataDecl, ...] = ()
    sig_decls: tuple[SigDecl, ...] = ()
    protocols: tuple[GProtocolDecl, ...] = ()
    pos: Pos | None = None

    def protocol(self, name: str) -> GProtocolDecl | None:
        for p in self.protocols:
            if p.name == name:
                return p
        return None

    @property
    def protocol_names(self) -> tuple[str, ...]:
        return tuple(p.name for p in self.protocols)


# ------------------------------------------------------------------- local nodes


@dataclass(frozen=True)
class LSend:
    message: Message
    peer: str
    pos: Pos | None = None


@dataclass(frozen=True)
class LRecv:
    message: Message
    peer: str
    pos: Pos | None = None


@dataclass(frozen=True)
class LChoice:
    subject: str
    branches: tuple[LBlock, ...]
    pos: Pos | None = None


@dataclass(frozen=True)
class LRecursion:
    var: str
    block: LBlock
    pos: Pos | None = None


@dataclass(frozen=True)
class LContinue:
    var: str
    pos: Pos | None = None


@dataclass(frozen=True)
class LDo:
    proto: QualifiedName
    role_args: tuple[str, ...] = ()
    pos: Pos | None = None


LNode = LSend | LRecv | LChoice | LRecursion | LContinue | LDo


@dataclass(frozen=True)
class LBlock:
    items: tuple[LNode, ...] = ()
    pos: Pos | None = None

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self) -> Iterator[LNode]:
        return iter(self.items)


@dataclass(frozen=True)
class LProtocolDecl:
    """A local protocol: the projection of a global protocol onto one role."""

    name: str
    role: str
    protocol_name: str
    block: LBlock = dc_field(default_factory=lambda: LBlock())
    pos: Pos | None = None

    @property
    def full_name(self) -> str:
        return f"{self.protocol_name}__{self.role}" if self.role else self.protocol_name


# ------------------------------------------------------------------------ helpers


def iter_gnodes(block: GBlock) -> Iterator[GNode]:
    """Yield every node of a global block, depth first."""
    for node in block.items:
        yield node
        if isinstance(node, GChoice):
            for branch in node.branches:
                yield from iter_gnodes(branch)
        elif isinstance(node, GRecursion):
            yield from iter_gnodes(node.block)


def iter_lnodes(block: LBlock) -> Iterator[LNode]:
    for node in block.items:
        yield node
        if isinstance(node, LChoice):
            for branch in node.branches:
                yield from iter_lnodes(branch)
        elif isinstance(node, LRecursion):
            yield from iter_lnodes(node.block)


def format_pos(pos: Pos | None) -> str:
    return f"{pos[0]}:{pos[1]}" if pos else "<unknown>"
