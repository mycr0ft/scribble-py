"""Projection: global protocol to local protocol.

``project(module, protocol, role)`` produces the local protocol a single role has to
follow, which is the standard Scribble projection. Two behaviours are worth stating
explicitly, because they are where projection implementations usually differ:

* A choice whose subject is somebody else is merged into a single local choice for the
  receiving role. Every branch must then start with a receive from the subject (that is
  the "directed" requirement checked here), otherwise the branch is not observable by
  that role and the local choice would not be well defined.
* Recursion whose body projects to nothing for a role is dropped, along with every
  ``continue`` that refers back to it, so a role that does not take part in a loop does
  not get a loop in its local protocol.
"""

from __future__ import annotations

from . import ast
from .errors import ProjectionError, UnsupportedError


class _Projector:
    def __init__(self, module: ast.Module) -> None:
        self.module = module
        self._visiting: set[tuple[str, str]] = set()

    # ------------------------------------------------------------------ protocol

    def project_protocol(
        self, proto: ast.GProtocolDecl, role: str, renaming: dict[str, str] | None = None
    ) -> ast.LBlock:
        droppable: set[str] = set()
        return self._block(proto.block, role, droppable, renaming or {})

    def project_all(self, proto: ast.GProtocolDecl) -> tuple[ast.LProtocolDecl, ...]:
        locals_: list[ast.LProtocolDecl] = []
        for role in proto.header.role_names:
            block = self.project_protocol(proto, role)
            locals_.append(
                ast.LProtocolDecl(
                    name=f"{proto.name}__{role}", role=role, protocol_name=proto.name, block=block
                )
            )
        return tuple(locals_)

    # -------------------------------------------------------------------- blocks

    def _block(
        self,
        block: ast.GBlock,
        role: str,
        dropped: set[str],
        renaming: dict[str, str],
    ) -> ast.LBlock:
        items: list[ast.LNode] = []
        for node in block.items:
            items.extend(self._node(node, role, dropped, renaming))
        return ast.LBlock(tuple(items))

    def _node(
        self,
        node: ast.GNode,
        role: str,
        dropped: set[str],
        renaming: dict[str, str],
    ) -> list[ast.LNode]:
        if isinstance(node, ast.GMsgTransfer):
            return self._msg_transfer(node, role, renaming)
        if isinstance(node, ast.GConnect):
            return self._msg_transfer(
                ast.GMsgTransfer(node.message, node.src, (node.dest,), node.pos), role, renaming
            )
        if isinstance(node, (ast.GDisconnect, ast.GWrap)):
            return []
        if isinstance(node, ast.GChoice):
            return self._choice(node, role, dropped, renaming)
        if isinstance(node, ast.GRecursion):
            # Probe the body with this variable assumed dropped: if the role does nothing
            # but continue the loop, the loop is invisible to it and goes away entirely.
            probe = self._block(node.block, role, dropped | {node.var}, renaming)
            if len(probe) == 0:
                dropped.add(node.var)
                return []
            body = self._block(node.block, role, dropped, renaming)
            return [ast.LRecursion(node.var, body, node.pos)]
        if isinstance(node, ast.GContinue):
            if node.var in dropped:
                return []
            return [ast.LContinue(node.var, node.pos)]
        if isinstance(node, ast.GDo):
            return self._do(node, role, renaming)
        raise ProjectionError(
            f"cannot project node {type(node).__name__}", getattr(node, "pos", None)
        )

    # ------------------------------------------------------------------ messages

    def _msg_transfer(
        self, node: ast.GMsgTransfer, role: str, renaming: dict[str, str]
    ) -> list[ast.LNode]:
        src = renaming.get(node.src, node.src)
        dests = tuple(renaming.get(d, d) for d in node.dests)
        if role == src:
            return [ast.LSend(node.message, dest, node.pos) for dest in dests]
        if role in dests:
            return [ast.LRecv(node.message, src, node.pos)]
        return []

    # -------------------------------------------------------------------- choice

    def _choice(
        self, node: ast.GChoice, role: str, dropped: set[str], renaming: dict[str, str]
    ) -> list[ast.LNode]:
        subject = renaming.get(node.subject, node.subject)
        branches: list[ast.LBlock] = []
        for branch in node.branches:
            branches.append(self._block(branch, role, dropped, renaming))
        if all(len(b) == 0 for b in branches):
            return []
        if role != subject:
            for gbranch, lbranch in zip(node.branches, branches, strict=True):
                if len(lbranch) == 0:
                    continue
                head = lbranch.items[0]
                if not isinstance(head, ast.LRecv) or head.peer != subject:
                    pos = getattr(head, "pos", node.pos)
                    raise ProjectionError(
                        f"choice at {subject}: branch for role {role} begins with "
                        f"an interaction that {role} does not observe from {subject}, so the "
                        "local choice is not well defined",
                        pos,
                    )
                del gbranch
        return [ast.LChoice(subject, tuple(branches), node.pos)]

    # ------------------------------------------------------------------------ do

    def _do(self, node: ast.GDo, role: str, renaming: dict[str, str]) -> list[ast.LNode]:
        target = self.module.protocol(node.proto.last)
        if target is None:
            raise ProjectionError(f"do refers to unknown protocol {node.proto}", node.pos)
        role_args = tuple(renaming.get(r, r) for r in node.role_args)
        if role not in role_args:
            return []
        mapping = dict(zip(target.header.role_names, role_args, strict=True))
        composed = {inner: renaming.get(outer, outer) for inner, outer in mapping.items()}
        if not self._participates(target, role, composed):
            return []
        return [ast.LDo(node.proto, role_args, node.pos)]

    def _participates(self, proto: ast.GProtocolDecl, role: str, renaming: dict[str, str]) -> bool:
        key = (proto.name, role)
        if key in self._visiting:
            raise UnsupportedError(
                f"do cycle through {proto.name} for role {role}: recursive subprotocols are "
                "not supported yet",
                proto.pos,
            )
        self._visiting.add(key)
        try:
            return len(self._block(proto.block, role, set(), renaming)) > 0
        finally:
            self._visiting.discard(key)


def project(module: ast.Module, protocol: str | ast.GProtocolDecl, role: str) -> ast.LProtocolDecl:
    """Project one global protocol onto one role."""
    if isinstance(protocol, str):
        found = module.protocol(protocol)
        if found is None:
            raise ProjectionError(f"no protocol named {protocol}")
        proto = found
    else:
        proto = protocol
    if role not in proto.header.role_names:
        raise ProjectionError(f"role {role} is not declared by protocol {proto.name}")
    projector = _Projector(module)
    block = projector.project_protocol(proto, role)
    return ast.LProtocolDecl(
        name=f"{proto.name}__{role}", role=role, protocol_name=proto.name, block=block
    )


def project_all(
    module: ast.Module, protocol: str | ast.GProtocolDecl
) -> tuple[ast.LProtocolDecl, ...]:
    """Project one global protocol onto every role it declares."""
    if isinstance(protocol, str):
        found = module.protocol(protocol)
        if found is None:
            raise ProjectionError(f"no protocol named {protocol}")
        proto = found
    else:
        proto = protocol
    return _Projector(module).project_all(proto)
