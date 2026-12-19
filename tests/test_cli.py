"""CLI tests."""

from __future__ import annotations

from pathlib import Path

from scribble.cli import main

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def test_version(capsys):
    try:
        main(["--version"])
    except SystemExit as exc:  # argparse exits for --version
        assert exc.code == 0
    assert "scribblec" in capsys.readouterr().out


def test_check_ok(capsys):
    assert main(["check", "-v", str(EXAMPLES / "negotiation.scr")]) == 0
    assert "ok" in capsys.readouterr().out


def test_check_reports_errors(capsys, tmp_path):
    bad = tmp_path / "bad.scr"
    bad.write_text("module m;\nglobal protocol P(role A, role B) { m() from A to X; }\n")
    assert main(["check", str(bad)]) == 1
    err = capsys.readouterr().err
    assert "role X is not declared" in err


def test_project_all_roles(capsys):
    assert main(["project", "--protocol", "Negotiation", str(EXAMPLES / "negotiation.scr")]) == 0
    out = capsys.readouterr().out
    assert "local protocol Negotiation__Buyer(role Buyer)" in out
    assert "local protocol Negotiation__Seller(role Seller)" in out


def test_project_single_role(capsys):
    code = main(
        [
            "project",
            "--protocol",
            "Broadcast",
            "--role",
            "Watcher",
            str(EXAMPLES / "multicast.scr"),
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "local protocol Broadcast__Watcher(role Watcher)" in out
    assert "rec Loop" not in out


def test_project_unknown_protocol(capsys):
    code = main(["project", "--protocol", "Nope", str(EXAMPLES / "negotiation.scr")])
    assert code == 1
    assert "no protocol named Nope" in capsys.readouterr().err


def test_parse_prints_module(capsys):
    assert main(["parse", str(EXAMPLES / "rpc.scr")]) == 0
    out = capsys.readouterr().out
    assert out.startswith("module rpc;")
    assert "global protocol RPC<sig Body>(role Client, role Server) {" in out
