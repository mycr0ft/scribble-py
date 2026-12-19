# scribble-py

Scribble is a protocol description language for multiparty session types: you write one
global protocol, the tool checks it, and it projects a local protocol per role that says
exactly which messages that role sends and receives.

**Documentation: <https://mycr0ft.github.io/scribble-py/>** (tutorial, language reference,
how the checks and projection actually work, and the surrounding research and tools).

This package is a from-scratch Python implementation of the language: parser, name
resolution, well-formedness checks, and projection. Code generation and session runtime
are next on the roadmap (see [ROADMAP.md](ROADMAP.md)).

```python
import scribble

module = scribble.parse_file("examples/negotiation.scr")
for error in scribble.validate(module):
    print(error)

seller = scribble.project(module, "Negotiation", "Seller")
print(seller.name)  # Negotiation__Seller
print(seller.block.items)  # receives the quote, then loops
```

Command line:

```
$ scribblec check examples/negotiation.scr
$ scribblec project --protocol Negotiation --role Seller examples/negotiation.scr
local protocol Negotiation__Seller(role Seller) {
  quote(Int) to Buyer;
  rec Round {
    choice at Buyer {
      accept(Int) from Buyer;
    } or {
      counter(Int) from Buyer;
      continue Round;
    }
  }
  ...
}
```

## What works today

| Stage | Status |
| --- | --- |
| Lexing and parsing of `module`, `import`, `data`/`sig` declarations, global protocols, message transfers (including multicast), choice, recursion, `do`, `connect`/`disconnect`/`wrap` | done |
| Name resolution: roles, parameters, message signatures, simple and qualified payload names, delegation `Proto@Role` | done |
| Well-formedness: choice shape and determinism, recursion scoping, `do` arity and role arguments, `do` cycle rejection | done |
| Projection: message transfer, multicast, observable choice merging, recursion dropping for uninvolved roles, subprotocol calls | done |
| Pretty-printing with idempotent round-trip | done |
| Local protocol to extended finite state machine, monitor generation | planned |
| Code generation (Python APIs, per-role skeletons) and session runtime | planned |
| Interruptible blocks, `local` protocol syntax, imports across modules | planned |

## Deliberate deviations from the reference implementation

* Identifiers must start with a letter or underscore. The reference parser's `ID` token
  also accepts names that start with a digit, which cannot survive a round trip through
  most code generators.
* `wrap` and `disconnect` parse but do not project yet. They change the connection
  structure rather than the message sequence, so projecting them means modelling a
  connection graph; until that exists, projection skips them instead of guessing.
* Recursive `do` (a protocol that reaches itself through subprotocol calls) is rejected
  with a diagnostic rather than approximated. Recursion through `rec`/`continue` works.
* Diagnostics are collected per module rather than stopping at the first error.

## Provenance and licensing

MPL-2.0. See [NOTICE](NOTICE) for the relationship to the reference implementation and to
the earlier unlicensed Python port.

## Documentation

The site is built with MkDocs Material from `docs/`, and published to GitHub Pages on every
push that touches it:

- [Your first protocol](https://mycr0ft.github.io/scribble-py/getting-started/first-protocol/)
- [Language reference](https://mycr0ft.github.io/scribble-py/language/reference/)
- [How checks work](https://mycr0ft.github.io/scribble-py/internals/checks/), with a failing
  example and the exact message for every check
- [How projection works](https://mycr0ft.github.io/scribble-py/internals/projection/), rules
  stated as equations, including the case where the naive implementation is wrong
- [People and tools around Scribble](https://mycr0ft.github.io/scribble-py/ecosystem/landscape/)

## Development

```
uv venv && uv pip install -e ".[dev,docs]"
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run mkdocs build --strict      # or: uv run mkdocs serve
```
