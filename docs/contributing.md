# Contributing

The repository is small and the gates are cheap to run, so the loop is short: change
something, run four commands, open a pull request.

## Set up

```console
$ git clone https://github.com/mycr0ft/scribble-py
$ cd scribble-py
$ uv venv && uv pip install -e ".[dev,docs]"
```

## The gate

```console
$ uv run pytest
$ uv run ruff check .
$ uv run ruff format --check .
$ uv run mypy
$ uv run mkdocs build --strict
```

`mypy` runs in strict mode over `src/scribble`, so an unannotated function fails the build.
That is deliberate: the AST is the contract other code reads, and an `Any` in it is a hole.

`mkdocs build --strict` fails on a broken internal link, which is how the docs stay honest
about their own structure.

## Code layout

| Path | What lives there |
| --- | --- |
| `src/scribble/_grammar.lark` | the grammar, with the lexing decisions commented in place |
| `src/scribble/parser.py` | parse tree to dataclasses, reserved-word check |
| `src/scribble/ast.py` | global and local nodes, walkers |
| `src/scribble/checks.py` | name resolution and well-formedness |
| `src/scribble/projection.py` | global to local |
| `src/scribble/pretty.py` | AST back to Scribble source |
| `src/scribble/cli.py` | `scribblec` |
| `tests/` | one file per stage, plus `test_unsupported.py` for the deliberate gaps |
| `docs/` | this site |

## Adding a construct

The order that works, learned from adding `do`:

1. Grammar rule plus a transformer method, and a test that parses it.
2. AST node, and a walker update if it is compound.
3. A check for everything the construct can get wrong.
4. A projection rule, or a decision to skip it and a paragraph in
   [Deviations](design/deviations.md).
5. A `pretty` branch and a round-trip test.
6. A section in the [language reference](language/reference.md), with a real example.

Step 6 is not optional. The documentation is the acceptance criterion a reader can check,
and a construct that exists only in code is a construct nobody can rely on.

## Writing docs that stay true

Two rules, both learned by breaking them:

- **Run every command you paste.** The transcripts in these pages are real output from
  `scribblec`. If you change a message in `checks.py`, grep the docs for the old text; the
  checks page quotes messages verbatim, and a stale quote is worse than no quote.
- **State the falsifier.** When a page says "the loop is dropped when the role does not take
  part in it", it also says which test would catch that being false. Prose that cannot state
  what would disprove it is describing a topic, not a claim.

`tests/test_docs.py` enforces the mechanical half of this: every diagnostic quoted in
[How checks work](internals/checks.md) must still exist in `checks.py`, the rules tagged
(P1) to (P4) must appear both in the docs page and in the projection module docstring, and
docstrings that contain LaTeX must be raw strings. If you rename a message, run the tests and
the failure tells you which page to fix.

## Commit and pull request style

Imperative subject line, a body that says what changed and why, no co-author trailers. One
logical change per pull request. If a change alters behaviour a user can see, the docs page
that describes it changes in the same pull request.

## Reporting a bug

A protocol file that this tool accepts but should reject (or rejects but should accept) is
the most valuable bug report there is, because it is a semantic disagreement rather than a
crash. Include the file, the command, what happened, and what you expected; if you have the
reference implementation's behaviour, include that too.
