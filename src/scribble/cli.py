"""Command line interface: ``scribblec``.

Subcommands mirror the reference tool where it matters (``parse`` and ``project``) and
add ``check`` for running the well-formedness pass on its own. Exit code is 0 on success
and 1 when any diagnostic is printed.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from . import ast, checks, parser, pretty, projection
from .errors import ScribbleError


def _load(paths: Sequence[str]) -> list[ast.Module]:
    modules = []
    for path in paths:
        modules.append(parser.parse_file(path))
    return modules


def _print_errors(errors: Sequence[ScribbleError], path: str | None = None) -> None:
    for error in errors:
        prefix = f"{path}: " if path else ""
        print(f"{prefix}{error}", file=sys.stderr)


def cmd_parse(args: argparse.Namespace) -> int:
    status = 0
    for path in args.files:
        try:
            module = parser.parse_file(path)
        except ScribbleError as exc:
            _print_errors([exc], path)
            status = 1
            continue
        print(pretty.module_text(module), end="")
    return status


def cmd_check(args: argparse.Namespace) -> int:
    status = 0
    for path in args.files:
        try:
            module = parser.parse_file(path)
        except ScribbleError as exc:
            _print_errors([exc], path)
            status = 1
            continue
        errors = checks.validate(module)
        if errors:
            _print_errors(errors, path)
            status = 1
        elif args.verbose:
            print(f"{path}: ok")
    return status


def cmd_project(args: argparse.Namespace) -> int:
    status = 0
    for path in args.files:
        try:
            module = parser.parse_file(path)
        except ScribbleError as exc:
            _print_errors([exc], path)
            status = 1
            continue
        errors = checks.validate(module)
        if errors:
            _print_errors(errors, path)
            status = 1
            continue
        if args.protocol is not None:
            proto = module.protocol(args.protocol)
            if proto is None:
                print(
                    f"{path}: error: no protocol named {args.protocol} "
                    f"(have: {', '.join(module.protocol_names) or 'none'})",
                    file=sys.stderr,
                )
                status = 1
                continue
            protos: tuple[ast.GProtocolDecl, ...] = (proto,)
        else:
            protos = module.protocols
        for proto in protos:
            roles = (args.role,) if args.role else proto.header.role_names
            for role in roles:
                try:
                    local = projection.project(module, proto, role)
                except ScribbleError as exc:
                    _print_errors([exc], path)
                    status = 1
                    continue
                print(pretty.local_protocol(local))
                print()
    return status


def build_parser() -> argparse.ArgumentParser:
    parser_ = argparse.ArgumentParser(
        prog="scribblec",
        description="Parse, check and project Scribble protocols.",
    )
    parser_.add_argument("--version", action="version", version=_version())
    sub = parser_.add_subparsers(dest="command", required=True)

    p_parse = sub.add_parser("parse", help="parse and pretty-print modules")
    p_parse.add_argument("files", nargs="+")
    p_parse.set_defaults(func=cmd_parse)

    p_check = sub.add_parser("check", help="run well-formedness checks")
    p_check.add_argument("-v", "--verbose", action="store_true")
    p_check.add_argument("files", nargs="+")
    p_check.set_defaults(func=cmd_check)

    p_project = sub.add_parser("project", help="project global protocols onto roles")
    p_project.add_argument("--protocol", help="protocol to project (default: all)")
    p_project.add_argument("--role", help="role to project onto (default: all)")
    p_project.add_argument("files", nargs="+")
    p_project.set_defaults(func=cmd_project)
    return parser_


def _version() -> str:
    try:
        from importlib.metadata import version

        return f"scribblec {version('scribble-py')}"
    except Exception:  # pragma: no cover
        return "scribblec unknown"


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
