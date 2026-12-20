"""scribble-py: the Scribble protocol language for multiparty session types, in Python.

The pipeline is small and explicit::

    module = scribble.parse(text)          # source -> AST
    errors = scribble.validate(module)     # name resolution + well-formedness
    local = scribble.project(module, "Negotiation", "Buyer")   # global -> local

Everything is pure Python and dependency-light (Lark for parsing).
"""

from __future__ import annotations

from .ast import (
    GBlock,
    GChoice,
    GConnect,
    GContinue,
    GDisconnect,
    GDo,
    GMsgTransfer,
    GProtocolDecl,
    GRecursion,
    GWrap,
    LBlock,
    LChoice,
    LContinue,
    LDo,
    LProtocolDecl,
    LRecursion,
    LRecv,
    LSend,
    Message,
    Module,
    QualifiedName,
    SigLit,
)
from .checks import validate, validate_or_raise
from .efsm import Efsm, EfsmState, EfsmTransition
from .efsm import from_module as efsm_for
from .errors import (
    NameError_,
    ParseError,
    ProjectionError,
    ScribbleError,
    UnsupportedError,
    WellFormednessError,
)
from .parser import parse, parse_file
from .projection import project, project_all

__all__ = [
    "Efsm",
    "EfsmState",
    "EfsmTransition",
    "GBlock",
    "GChoice",
    "GConnect",
    "GContinue",
    "GDisconnect",
    "GDo",
    "GMsgTransfer",
    "GProtocolDecl",
    "GRecursion",
    "GWrap",
    "LBlock",
    "LChoice",
    "LContinue",
    "LDo",
    "LProtocolDecl",
    "LRecursion",
    "LRecv",
    "LSend",
    "Message",
    "Module",
    "NameError_",
    "ParseError",
    "ProjectionError",
    "QualifiedName",
    "ScribbleError",
    "SigLit",
    "UnsupportedError",
    "WellFormednessError",
    "efsm_for",
    "parse",
    "parse_file",
    "project",
    "project_all",
    "validate",
    "validate_or_raise",
]

__version__ = "0.1.0"
