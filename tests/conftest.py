"""Shared test helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

import scribble

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def parse():
    def _parse(text: str) -> scribble.Module:
        return scribble.parse(text, source="<test>")

    return _parse


@pytest.fixture
def example() -> callable[[str], scribble.Module]:
    def _example(name: str) -> scribble.Module:
        return scribble.parse_file(EXAMPLES / name)

    return _example


def gblock_of(module: scribble.Module, protocol: str) -> scribble.GBlock:
    proto = module.protocol(protocol)
    assert proto is not None, f"no protocol {protocol}"
    return proto.block
