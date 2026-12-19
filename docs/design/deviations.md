# Deviations from the reference implementation

This page is the contract about compatibility. Every difference between this implementation
and `scribble-java` that a user could notice is listed here, with the reason and with what
would change the decision. If you find a difference that is not on this page, that is a bug,
not a design choice: please [report it](../contributing.md).

There are four kinds of entry, and it matters which kind you are reading:

| Kind | Meaning |
| --- | --- |
| Stricter | This implementation rejects something the reference accepts. A file written for this tool also works there; not the reverse. |
| Gap | Constructs that parse and check but are not fully processed. |
| Rejected | Constructs the reference supports that this one refuses, with a diagnostic. |
| Metadata only | Parsed, preserved in the AST, and ignored by the checks and projection. |

## Stricter: identifiers must start with a letter or underscore

The reference lexer's `ID` token accepts names that begin with a digit (`(LETTER | DIGIT |
UNDERSCORE)*`). This grammar requires `[A-Za-z_][A-Za-z0-9_]*`.

**Why.** A name such as `2phase` cannot survive a round trip through a code generator or a
generated Python identifier, and the first thing that breaks is the code that a user
generates from the protocol. Rejecting it at parse time turns a downstream puzzle into a
diagnostic with a line and column.

**What would change it.** A real protocol in the wild that uses a leading digit. None was
found in the ABCD use-case archive or the reference implementation's test suite.

## Stricter: reserved words cannot be used as names

`module`, `protocol`, `role`, `choice`, `do`, and the rest of the keyword list are rejected
wherever an identifier is expected. In the reference grammar this is a lexer accident rather
than a rule; here it is an explicit check that runs after parsing, which is what makes the
message readable:

```console
$ scribblec check bad.scr
bad.scr: 1:47: parse error: choice is a reserved word and cannot be used as a name
```

**Why.** The alternative is either a lexer that chops identifiers in half (`done` into `do`
plus `ne`, which the first version of this grammar did) or a parser that accepts
`role choice` and then produces nonsense downstream.

**What would change it.** Nothing foreseeable: using a keyword as a name is a mistake in any
reader's eyes.

## Gap: `wrap` and `disconnect` parse but do not project

Both constructs are parsed, checked for role declarations, printed by the pretty-printer, and
then **skipped** by projection. `connect` is projected as an ordinary message transfer, since
that is what it looks like, but `wrap` and `disconnect` change which connections exist rather
than what is sent on them.

**Why.** Projecting them correctly means carrying a connection graph through the projection:
a local protocol would need to describe establishing and tearing down sessions, not just
ordering messages. Doing that badly, by inventing a message for each, would produce local
protocols that are wrong in a way that compiles. Skipping is visible and honest; inventing is
not.

**What would change it.** A design for connection state in the local protocol, which is on
the [roadmap](../roadmap.md) under language coverage. Until then, a protocol that relies on
`wrap` for its correctness will project to a local protocol that under-specifies it, and this
paragraph is the warning.

## Rejected: recursive `do`

A protocol that reaches itself through `do` calls is rejected:

```console
$ scribblec check self.scr
self.scr: 2:1: well-formedness error: do cycle Q -> Q: recursive subprotocols are not supported yet
```

**Why.** Projection of a call needs the callee's local protocol, which for a cycle needs the
caller's, which needs the callee's. The fix is a fixpoint computation over the call graph,
with the EFSM as the intermediate form. Until that exists, an approximation would either
loop forever or silently emit a truncated protocol.

**What would change it.** The EFSM milestone. `rec`/`continue` covers the loop case today
and is what the examples use.

## Metadata only: `aux`, `explicit`, and `import`

Parsed and preserved on the AST; they do not affect checks or projection.

- `aux` and `explicit` select variants of the reference tool's own checking and code
  generation. Reproducing them matters once code generation exists, not before.
- `import` is kept as written but not resolved, so names from an imported module are not
  visible in a body. A protocol that needs a type from another module has to declare it
  locally for now.

Both are on the [roadmap](../roadmap.md). The distinction matters for a reader: a file that
imports a module will *check* here, because imports are not followed, and the mistake will
show up when a name that should have resolved does not.

## Not a deviation, but worth stating: errors are collected

`scribble.validate` returns every diagnostic it finds, and `scribblec check` prints them all
before exiting. This is a difference in ergonomics rather than in the language: it means one
run of the checker can fix a whole file instead of revealing the next mistake each time. A
caller who wants fail-fast behaviour calls `validate_or_raise`, which raises the first
diagnostic.
