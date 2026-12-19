"""Rendering ASTs back to Scribble source.

Round-tripping matters for two reasons: it is the cheapest way to test the parser at
volume, and projected local protocols need to be readable by a human reviewer before any
code generation exists.
"""

from __future__ import annotations

from . import ast

INDENT = "  "


def message_text(message: ast.Message) -> str:
    return str(message)


def _params(params: tuple[ast.Param, ...]) -> str:
    if not params:
        return ""
    inner = ", ".join(f"{p.kind} {p.name}" for p in params)
    return f"<{inner}>"


def _roles(roles: tuple[ast.RoleDecl, ...]) -> str:
    inner = ", ".join(f"role {r.name}" for r in roles)
    return f"({inner})"


def _join_branches(head: str, bodies: list[str], pad: str) -> str:
    """Render ``choice at X { ... } or { ... }`` with the braces on the join lines."""
    text = f"{head}{{\n{bodies[0]}\n{pad}}}" if bodies[0] else f"{head}{{}}"
    for body in bodies[1:]:
        text += f" or {{\n{body}\n{pad}}}" if body else " or {}"
    return text


def global_block(block: ast.GBlock, indent: int = 1) -> str:
    pad = INDENT * indent
    lines: list[str] = []
    for node in block.items:
        if isinstance(node, ast.GMsgTransfer):
            dests = ", ".join(node.dests)
            lines.append(f"{pad}{message_text(node.message)} from {node.src} to {dests};")
        elif isinstance(node, ast.GConnect):
            lines.append(f"{pad}{message_text(node.message)} connect {node.src} to {node.dest};")
        elif isinstance(node, ast.GDisconnect):
            lines.append(f"{pad}disconnect {node.left} and {node.right};")
        elif isinstance(node, ast.GWrap):
            lines.append(f"{pad}wrap {node.src} to {node.dest};")
        elif isinstance(node, ast.GChoice):
            bodies = [global_block(branch, indent + 1) for branch in node.branches]
            text = _join_branches(f"{pad}choice at {node.subject} ", bodies, pad)
            lines.append(text)
        elif isinstance(node, ast.GRecursion):
            body = global_block(node.block, indent + 1)
            lines.append(f"{pad}rec {node.var} {{")
            if body:
                lines.append(body)
            lines.append(f"{pad}}}")
        elif isinstance(node, ast.GContinue):
            lines.append(f"{pad}continue {node.var};")
        elif isinstance(node, ast.GDo):
            args = ""
            if node.nonrole_args:
                args = "<" + ", ".join(_arg_text(a) for a in node.nonrole_args) + ">"
            roles = "(" + ", ".join(node.role_args) + ")"
            lines.append(f"{pad}do {node.proto}{args}{roles};")
        else:  # pragma: no cover
            raise TypeError(f"cannot render {type(node).__name__}")
    return "\n".join(lines)


def _arg_text(arg: ast.Arg) -> str:
    if isinstance(arg, ast.SigLit):
        return str(arg)
    return str(arg)


def global_protocol(proto: ast.GProtocolDecl) -> str:
    mods = " ".join(proto.mods)
    prefix = f"{mods} " if mods else ""
    header = (
        f"{prefix}global protocol {proto.name}"
        f"{_params(proto.header.params)}{_roles(proto.header.roles)}"
    )
    body = global_block(proto.block)
    if body:
        return f"{header} {{\n{body}\n}}"
    return f"{header} {{\n}}"


def module_text(module: ast.Module) -> str:
    parts: list[str] = [f"module {module.name};"]
    for imp in module.imports:
        alias = f" as {imp.alias}" if imp.alias else ""
        parts.append(f"import {imp.module}{alias};")
    for data_decl in module.data_decls:
        parts.append(
            f'data <{data_decl.schema}> "{data_decl.ext_name}" from "{data_decl.ext_source}"'
            f" as {data_decl.name};"
        )
    for sig_decl in module.sig_decls:
        parts.append(
            f'sig <{sig_decl.schema}> "{sig_decl.ext_name}" from "{sig_decl.ext_source}"'
            f" as {sig_decl.name};"
        )
    for proto in module.protocols:
        parts.append(global_protocol(proto))
    return "\n\n".join(parts) + "\n"


def local_block(block: ast.LBlock, indent: int = 1) -> str:
    pad = INDENT * indent
    lines: list[str] = []
    for node in block.items:
        if isinstance(node, ast.LSend):
            lines.append(f"{pad}{message_text(node.message)} to {node.peer};")
        elif isinstance(node, ast.LRecv):
            lines.append(f"{pad}{message_text(node.message)} from {node.peer};")
        elif isinstance(node, ast.LChoice):
            bodies = [local_block(branch, indent + 1) for branch in node.branches]
            text = _join_branches(f"{pad}choice at {node.subject} ", bodies, pad)
            lines.append(text)
        elif isinstance(node, ast.LRecursion):
            body = local_block(node.block, indent + 1)
            lines.append(f"{pad}rec {node.var} {{")
            if body:
                lines.append(body)
            lines.append(f"{pad}}}")
        elif isinstance(node, ast.LContinue):
            lines.append(f"{pad}continue {node.var};")
        elif isinstance(node, ast.LDo):
            roles = "(" + ", ".join(node.role_args) + ")"
            lines.append(f"{pad}do {node.proto}{roles};")
        else:  # pragma: no cover
            raise TypeError(f"cannot render {type(node).__name__}")
    return "\n".join(lines)


def local_protocol(local: ast.LProtocolDecl) -> str:
    header = f"local protocol {local.name}(role {local.role})"
    body = local_block(local.block)
    if body:
        return f"{header} {{\n{body}\n}}"
    return f"{header} {{\n}}"
