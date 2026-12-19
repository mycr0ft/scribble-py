# Language reference

Everything the parser in this implementation accepts, in the order a file uses it. Where a
construct is accepted but treated specially, the restriction is stated next to it and
cross-linked. Constructs the reference implementation has and this one does not are listed
on [Deviations](../design/deviations.md).

## Lexical structure

| Element | Form | Notes |
| --- | --- | --- |
| Identifier | `[A-Za-z_][A-Za-z0-9_]*` | Must start with a letter or underscore. |
| Reserved words | `module import data sig type protocol as global local explicit aux role self from to connect wrap disconnect and choice at or rec continue do` | Checked after parsing; using one as a name is a parse error. |
| String literal | `"..."`, backslash escapes allowed | Used for external type and source names. |
| Comments | `// to end of line` and `/* block */` | Ignored, not nested. |
| Whitespace | spaces, tabs, newlines, form feed | Ignored. |

## Modules

```scribble
module hello;
module org.example.hello;
```

A file is one module. The name may be dotted; the last component is what `do` and
`import` refer to inside the file.

## Imports

```scribble
import other.module;
import other.module as om;
```

Parsed and kept in the AST. Cross-module resolution is not implemented yet, so an imported
name is not visible in a body: [Roadmap](../roadmap.md).

## Type declarations

```scribble
data <schema> "external.name" from "source" as Alias;
type <schema> "external.name" from "source" as Alias;   // same thing
sig  <schema> "external.name" from "source" as SigAlias;
```

`data` (or its synonym `type`) declares a payload type; `sig` declares a message signature
that a message may refer to by name instead of spelling out. The bracketed schema and the
two quoted strings are opaque metadata for code generation. The alias is what the body
uses.

A payload name in a message must resolve to one of: a declared data type, a data parameter
of the enclosing protocol, or (for `sig`) a declared signature or signature parameter.

## Protocol declarations

```scribble
global protocol Name<params>(role R1, role R2, ...) {
  ...
}
```

The optional modifier list before `global` may be `aux`, `explicit`, or `aux explicit`.
Both are parsed and preserved in the AST; neither changes what the checks or projection do
yet.

Parameters:

```scribble
global protocol Echo<data T>(role A, role B) { ... }
global protocol Wrap<data T, sig S>(role A, role B) { ... }
```

A protocol needs at least one role. Role names and parameter names share one namespace
inside the protocol, so `global protocol P<data R>(role R)` is rejected.

## Interactions

### Message transfer

```scribble
op(payload, payload, ...) from Sender to Receiver;
op() from Sender to Receiver;
() from Sender to Receiver;
op(payload) from Sender to R1, R2, R3;
```

The sender and receivers must be declared roles and must differ; a receiver may not be
listed twice. Payload elements are:

| Form | Meaning |
| --- | --- |
| `Alias` | a declared data type or a data parameter |
| `pkg.Type` | a qualified data name, resolved by the code generator |
| `Proto@Role` | a delegated channel to `Role` of the protocol `Proto` |

A message may also be a bare name, `Req from A to B`, when the name is a declared
signature (`sig ... as Req`) or a signature parameter.

### Choice

```scribble
choice at R {
  ...
} or {
  ...
}
```

At least two branches are required. Every branch must begin with a message from `R`, and
those first messages must have distinct labels. See [Choices and
recursion](../getting-started/choices-and-recursion.md) for why both rules exist, and what
each looks like when violated.

### Recursion

```scribble
rec Loop {
  ...
  continue Loop;
}
```

`continue` must appear inside the `rec` that declares its variable, and two nested `rec`
blocks may not reuse a name. A `rec` whose body projects to nothing for some role is
dropped from that role's local protocol, along with its `continue`s.

### Subprotocol call

```scribble
do Other(a, b);
do Other<Int, String>(a, b);
```

Non-role arguments (angle brackets, optional) instantiate the callee's parameters, role
arguments (parentheses, required) name which roles of the caller play which roles of the
callee, positionally. The counts must match the callee's declaration and the role
arguments must be distinct. A call that would reach itself is rejected:
[Deviations](../design/deviations.md).

### Connection interactions

```scribble
connect A to B;
op() connect A to B;
disconnect A and B;
wrap A to B;
```

Parsed and checked; skipped by projection. These describe how connections are established
and torn down rather than what is said on them, and projecting them needs a connection
graph that does not exist yet: [Deviations](../design/deviations.md).

## Local protocols

Projection produces local protocols. The language itself has a `local` form, which the
reference implementation can parse; this one parses only `global` and renders locals as
output. The rendered shape is:

```scribble
local protocol P__R(role R) {
  op(payload) to Peer;
  op(payload) from Peer;
  choice at R { ... } or { ... }
  rec Loop { ... continue Loop; }
  do Other(a, b);
}
```

`to Peer` and `from Peer` replace the sender/receiver pair of the global interaction;
everything else is preserved as written.

## Diagnostics

Parse errors and well-formedness diagnostics both print as `line:column: kind: message`.
The kinds are `parse error`, `well-formedness error`, `projection error`, and
`unsupported`. Library callers get them as `ScribbleError` subclasses carrying `.pos`.
