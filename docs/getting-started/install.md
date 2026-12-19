# Install

## Requirements

Python 3.10 or newer. The only runtime dependency is [Lark](https://github.com/lark-parser/lark),
the parser generator the grammar is written for.

## As a tool

```console
$ uv tool install scribble-py
$ scribblec --version
scribblec 0.1.0
```

or with pip:

```console
$ pip install scribble-py
```

That gives you the `scribblec` command:

```console
$ scribblec check protocol.scr          # run the checks; exit 1 on any diagnostic
$ scribblec check -v protocol.scr       # also print "ok" for files that pass
$ scribblec parse protocol.scr          # parse and pretty-print
$ scribblec project protocol.scr        # project every protocol onto every role
$ scribblec project --protocol RPC --role Client protocol.scr
```

Every subcommand takes one or more files. `scribblec parse` normalises the source: the
output is the same program, re-rendered from the AST, so a diff between your file and
`scribblec parse` shows what the pretty-printer would change.

## As a library

```console
$ pip install scribble-py
```

```python
import scribble

module = scribble.parse_file("protocol.scr")  # or scribble.parse(text)
errors = scribble.validate(module)  # list of diagnostics, empty if clean
local = scribble.project(module, "RPC", "Client")
locals_ = scribble.project_all(module, "RPC")  # every role at once
```

`scribble.parse` raises `scribble.ParseError` if the file does not parse; `validate`
returns a list rather than raising, so a caller can report every problem in a file at
once; `project` raises `scribble.ProjectionError` (or `UnsupportedError` for the
constructs listed on the [deviations page](../design/deviations.md)).

## From source

```console
$ git clone https://github.com/mycr0ft/scribble-py
$ cd scribble-py
$ uv venv && uv pip install -e ".[dev]"
$ uv run pytest
$ uv run ruff check . && uv run mypy
```

The documentation you are reading is built with MkDocs Material:

```console
$ uv pip install -e ".[docs]"
$ uv run mkdocs serve      # http://127.0.0.1:8000
$ uv run mkdocs build --strict
```
