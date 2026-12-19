r"""Name resolution and well-formedness checks.

``validate`` returns every diagnostic it finds rather than stopping at the first one, so
the CLI can report a whole file in one pass. The checks implemented here are the subset
that projection actually depends on:

* declared-ness of roles, message names and simple payload names;
* choice shape and determinism;
* recursion scoping (``continue`` only inside its ``rec``, no duplicate variable in one
  scope);
* ``do`` arity and role arguments against the referenced protocol.

The choice rules are the ones worth writing down. For a choice at subject \(s\) with
branches \(B_1 \dots B_n\), where \(\mathrm{head}(B)\) is the first interaction of a
branch and \(\mathrm{label}\) is the message operator, this module enforces

\[
n \ge 2, \qquad
\forall i.\ \mathrm{head}(B_i) = s \to \vec{q_i} : m_i, \qquad
\mathrm{label}(m_i) \ne \mathrm{label}(m_j) \text{ for } i \ne j .
\tag{C1}
\]

The first conjunct rejects a choice that decides nothing; the second rejects a branch in
which the deciding role is not the one being observed; the third rejects two branches that
the receiver cannot tell apart. Together they are what projection needs in order to merge
a choice into a local choice whose branches are distinguishable by their first receive
(cf. rule (P2) in :mod:`scribble.projection`).

Not checked here, and deliberately: deadlock freedom beyond what projection implies,
reachability of a branch, payload type well-formedness for qualified names, and
cross-module resolution. Those are listed in docs/design/deviations.md and ROADMAP.md so a
reader discovers them by reading rather than by experiment.
"""

from __future__ import annotations

from . import ast
from .errors import ScribbleError, WellFormednessError

RESERVED_PREFIX = "__"


class _Checker:
    def __init__(self, module: ast.Module) -> None:
        self.module = module
        self.errors: list[ScribbleError] = []

    # ------------------------------------------------------------------ helpers

    def _error(self, message: str, pos: ast.Pos | None = None) -> None:
        self.errors.append(WellFormednessError(message, pos))

    # ------------------------------------------------------------------- module

    def check(self) -> list[ScribbleError]:
        seen: set[str] = set()
        for proto in self.module.protocols:
            if proto.name in seen:
                self._error(f"duplicate protocol name {proto.name}", proto.pos)
            seen.add(proto.name)
        aliases = [(d.name, d.pos) for d in self.module.data_decls]
        aliases += [(s.name, s.pos) for s in self.module.sig_decls]
        for alias, alias_pos in aliases:
            if alias.startswith(RESERVED_PREFIX):
                self._error(f"name {alias} uses the reserved {RESERVED_PREFIX} prefix", alias_pos)
        self._do_cycles()
        for proto in self.module.protocols:
            self._protocol(proto)
        return self.errors

    def _do_cycles(self) -> None:
        """Reject mutually recursive ``do`` chains: projection does not support them yet."""
        graph: dict[str, set[str]] = {p.name: set() for p in self.module.protocols}
        for proto in self.module.protocols:
            for node in ast.iter_gnodes(proto.block):
                if isinstance(node, ast.GDo):
                    graph[proto.name].add(node.proto.last)

        state: dict[str, int] = {}  # 1 = on stack, 2 = done

        def visit(name: str, path: list[str]) -> None:
            if state.get(name) == 2:
                return
            if state.get(name) == 1:
                cycle = " -> ".join([*path, name])
                proto = self.module.protocol(name)
                self._error(
                    f"do cycle {cycle}: recursive subprotocols are not supported yet",
                    proto.pos if proto is not None else None,
                )
                return
            state[name] = 1
            for target in graph.get(name, ()):
                visit(target, [*path, name])
            state[name] = 2

        for name in graph:
            visit(name, [])

    # ----------------------------------------------------------------- protocol

    def _protocol(self, proto: ast.GProtocolDecl) -> None:
        header = proto.header
        roles: set[str] = set()
        for role in header.roles:
            if role.name in roles:
                self._error(f"duplicate role {role.name} in protocol {proto.name}", role.pos)
            if role.name.startswith(RESERVED_PREFIX):
                self._error(
                    f"role name {role.name} uses the reserved {RESERVED_PREFIX} prefix", role.pos
                )
            roles.add(role.name)
        params: set[str] = set()
        for param in header.params:
            if param.name in params:
                self._error(f"duplicate parameter {param.name} in protocol {proto.name}", param.pos)
            params.add(param.name)
        for clash in roles & params:
            self._error(f"name {clash} is declared both as a role and as a parameter", proto.pos)

        sigs = {s.name for s in self.module.sig_decls}
        data = {d.name for d in self.module.data_decls}
        self._block(proto.block, proto, roles, params, sigs, data, [])

    # -------------------------------------------------------------------- blocks

    def _block(
        self,
        block: ast.GBlock,
        proto: ast.GProtocolDecl,
        roles: set[str],
        params: set[str],
        sigs: set[str],
        data: set[str],
        scopes: list[set[str]],
    ) -> None:
        for node in block.items:
            self._node(node, proto, roles, params, sigs, data, scopes)

    def _node(
        self,
        node: ast.GNode,
        proto: ast.GProtocolDecl,
        roles: set[str],
        params: set[str],
        sigs: set[str],
        data: set[str],
        scopes: list[set[str]],
    ) -> None:
        if isinstance(node, ast.GMsgTransfer):
            self._roles(node.src, roles, node.pos)
            for dest in node.dests:
                self._roles(dest, roles, node.pos)
            if node.src in node.dests:
                self._error(f"message {node.message} is sent from {node.src} to itself", node.pos)
            if len(set(node.dests)) != len(node.dests):
                self._error(f"message {node.message} has a duplicated recipient", node.pos)
            self._message(node.message, params, sigs, data, roles)
            return
        if isinstance(node, ast.GConnect):
            self._roles(node.src, roles, node.pos)
            self._roles(node.dest, roles, node.pos)
            self._message(node.message, params, sigs, data, roles)
            return
        if isinstance(node, ast.GDisconnect):
            self._roles(node.left, roles, node.pos)
            self._roles(node.right, roles, node.pos)
            return
        if isinstance(node, ast.GWrap):
            self._roles(node.src, roles, node.pos)
            self._roles(node.dest, roles, node.pos)
            return
        if isinstance(node, ast.GChoice):
            self._choice(node, proto, roles, params, sigs, data, scopes)
            return
        if isinstance(node, ast.GRecursion):
            active = set().union(*scopes) if scopes else set()
            if node.var in active:
                self._error(f"recursion variable {node.var} is already in scope", node.pos)
            self._block(node.block, proto, roles, params, sigs, data, [*scopes, {node.var}])
            return
        if isinstance(node, ast.GContinue):
            if not any(node.var in scope for scope in scopes):
                self._error(f"continue of {node.var} outside its rec block", node.pos)
            return
        if isinstance(node, ast.GDo):
            self._do(node, roles, node.pos)
            return
        self._error(f"unhandled node {type(node).__name__}")  # pragma: no cover

    # -------------------------------------------------------------------- choice

    def _choice(
        self,
        node: ast.GChoice,
        proto: ast.GProtocolDecl,
        roles: set[str],
        params: set[str],
        sigs: set[str],
        data: set[str],
        scopes: list[set[str]],
    ) -> None:
        self._roles(node.subject, roles, node.pos)
        if len(node.branches) < 2:
            self._error(f"choice at {node.subject} needs at least two branches", node.pos)
        labels: list[tuple[str, ast.Pos | None]] = []
        for index, branch in enumerate(node.branches):
            if len(branch) == 0:
                self._error(f"branch {index + 1} of choice at {node.subject} is empty", node.pos)
                continue
            head = branch.items[0]
            if not isinstance(head, ast.GMsgTransfer) or head.src != node.subject:
                self._error(
                    f"branch {index + 1} of choice at {node.subject} does not start with a "
                    f"message from {node.subject}",
                    getattr(head, "pos", node.pos),
                )
            elif isinstance(head, ast.GMsgTransfer):
                labels.append((head.message.label(), head.pos))
            self._block(branch, proto, roles, params, sigs, data, scopes)
        seen: dict[str, ast.Pos | None] = {}
        for label, pos in labels:
            if label in seen:
                self._error(
                    f"choice at {node.subject} has two branches starting with the same "
                    f"message label {label!r}",
                    pos,
                )
            seen.setdefault(label, pos)

    # ------------------------------------------------------------------ messages

    def _message(
        self,
        message: ast.Message,
        params: set[str],
        sigs: set[str],
        data: set[str],
        roles: set[str],
    ) -> None:
        if message.sig is None:
            name = message.name.last if message.name is not None else ""
            if name not in params and name not in sigs:
                self._error(
                    f"message {name} is neither a signature parameter nor a declared signature",
                    message.pos,
                )
            return
        for elem in message.sig.elems:
            if elem.kind == "simple":
                if elem.name.last not in params and elem.name.last not in data:
                    self._error(
                        f"payload element {elem.name} is neither a declared data type nor a "
                        "data parameter",
                        elem.pos,
                    )
            elif elem.kind == "delegation":
                target = self.module.protocol(elem.name.last)
                if target is None:
                    self._error(f"delegation of unknown protocol {elem.name}", elem.pos)
                elif elem.target is not None and elem.target not in target.header.role_names:
                    self._error(
                        f"delegation target role {elem.target} is not declared by protocol "
                        f"{elem.name}",
                        elem.pos,
                    )

    # ------------------------------------------------------------------------ do

    def _do(self, node: ast.GDo, roles: set[str], pos: ast.Pos | None) -> None:
        target = self.module.protocol(node.proto.last)
        if target is None:
            self._error(f"do refers to unknown protocol {node.proto}", pos)
            return
        if len(node.role_args) != len(target.header.role_names):
            self._error(
                f"do {node.proto} passes {len(node.role_args)} role arguments but the "
                f"protocol declares {len(target.header.role_names)} roles",
                pos,
            )
        if len(set(node.role_args)) != len(node.role_args):
            self._error(f"do {node.proto} passes a duplicated role argument", pos)
        for role in node.role_args:
            self._roles(role, roles, pos)
        if len(node.nonrole_args) != len(target.header.params):
            self._error(
                f"do {node.proto} passes {len(node.nonrole_args)} non-role arguments but the "
                f"protocol declares {len(target.header.params)} parameters",
                pos,
            )

    def _roles(self, role: str, roles: set[str], pos: ast.Pos | None) -> None:
        if role not in roles:
            self._error(f"role {role} is not declared by this protocol", pos)


def validate(module: ast.Module) -> list[ScribbleError]:
    """Return every well-formedness diagnostic for a module."""
    return _Checker(module).check()


def validate_or_raise(module: ast.Module) -> None:
    """Raise the first diagnostic for a module, if any."""
    errors = validate(module)
    if errors:
        raise errors[0]
