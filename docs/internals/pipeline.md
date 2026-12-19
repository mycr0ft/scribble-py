# Pipeline and data model

The library is three transformations and one data model. Nothing in it is clever; the
value is that each stage is small enough to read in one sitting and that every stage can be
exercised on its own.

```text
source text
    |  parser.parse
    v
Module  -------------->  list[ScribbleError]      checks.validate
    |                          |
    |  projection.project      |  (empty means well formed)
    v                          v
LProtocolDecl            scribblec check
```

## Stage 1: text to tree

`scribble.parse(text)` runs Lark over [`_grammar.lark`](https://github.com/mycr0ft/scribble-py/blob/main/src/scribble/_grammar.lark)
and transforms the parse tree into dataclasses. Two properties are worth knowing:

- Positions are propagated, so every node knows its `(line, column)` and every diagnostic
  can point at source.
- Reserved words are rejected after transformation rather than during lexing, which is what
  makes the message `choice is a reserved word and cannot be used as a name` possible
  instead of a token-level error.

`scribble.parse_file(path)` is the same with a filename for the error prefix.

## Stage 2: the data model

Every node is a frozen dataclass, so trees compare by value and can be hashed. That is what
makes the round-trip test (`pretty(parse(pretty(m))) == pretty(m)`) meaningful.

Global nodes ([`ast.py`](https://github.com/mycr0ft/scribble-py/blob/main/src/scribble/ast.py)):

| Node | Fields | Written as |
| --- | --- | --- |
| `Module` | `name`, `imports`, `data_decls`, `sig_decls`, `protocols` | the file |
| `GProtocolDecl` | `header`, `block`, `mods` | `global protocol P<...>(role A, ...) { ... }` |
| `GProtoHeader` | `name`, `params`, `roles` | the header line |
| `GBlock` | `items` | `{ ... }` |
| `GMsgTransfer` | `message`, `src`, `dests` | `m(T) from A to B, C;` |
| `GChoice` | `subject`, `branches` | `choice at A { } or { }` |
| `GRecursion` | `var`, `block` | `rec X { }` |
| `GContinue` | `var` | `continue X;` |
| `GDo` | `proto`, `nonrole_args`, `role_args` | `do P<Int>(A, B);` |
| `GConnect`, `GDisconnect`, `GWrap` | endpoints, optional message | `connect A to B;` etc. |

Message nodes are shared between the two layers: `Message` is either a `SigLit` (an
operator plus `PayElem`s) or a bare `QualifiedName`, and `PayElem` records which of the
three payload forms it is (`simple`, `qualified`, `delegation`).

Local nodes are the projected counterparts: `LSend`, `LRecv`, `LChoice`, `LRecursion`,
`LContinue`, `LDo`, plus `LProtocolDecl` (`name`, `role`, `protocol_name`, `block`). They
carry a peer instead of a sender/receiver pair, which is the whole difference.

`iter_gnodes` and `iter_lnodes` walk a block depth first, including choice branches and
recursion bodies. The checks and the identifier scan both use them, so a new node type
added in one place is picked up everywhere.

## Stage 3: checks

`checks.validate(module)` returns `list[ScribbleError]`. It does not raise, on purpose: the
CLI prints everything in one pass, and a caller who wants fail-fast calls
`validate_or_raise`.

Three internal passes, in order, because each assumes the previous one ran:

1. module shape: duplicate protocol names, reserved `__` prefixes, `do` cycles;
2. per protocol: duplicate roles and parameters, the role/parameter name clash;
3. per interaction: role declarations, message and payload resolution, choice shape,
   recursion scoping, subprotocol arity.

Each check is documented with a failing example in [How checks work](checks.md).

## Stage 4: projection

`projection.project(module, protocol, role)` returns an `LProtocolDecl`. The rules are
stated as equations, with the two places where the naive implementation is wrong, in [How
projection works](projection.md).

## Stage 5: rendering

`pretty` prints a module or a local protocol back as Scribble source. It exists for three
reasons: `scribblec parse` normalises a file, `scribblec project` has to show something,
and the round-trip test needs a renderer to compare against.

## Why this shape

The alternatives were a single-pass visitor over the parse tree (faster to write, hard to
test) and an IR with explicit type checking (a much larger project). The three-stage split
was chosen because each stage has a property that can be tested alone: the parser has round
trip, the checks have one failing example per rule, and projection has the shape assertions
on the examples. When the EFSM stage arrives it will slot in after projection without any of
this moving.

## Adding a construct

The order that works, learned from adding `do`:

1. grammar rule and a transformer method, with a test that parses it;
2. AST node;
3. a check for everything the construct can get wrong;
4. a projection rule, or an explicit decision to skip it and a line in
   [Deviations](../design/deviations.md);
5. a rendering branch in `pretty`, and a round-trip test;
6. a docs page section, because the docs are the acceptance criterion a reader can check.
