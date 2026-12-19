# How checks work

`scribble.validate(module)` walks a parsed module and returns a list of diagnostics; an
empty list means the module is well formed. `scribble.validate_or_raise(module)` raises the
first one instead, and `scribblec check` prints them all and exits 1 if there were any.

The checks are grouped into three passes, in this order, because later passes assume the
earlier ones:

1. **Module shape** - duplicate protocol names, reserved prefixes, `do` cycles.
2. **Protocol shape, per protocol** - roles, parameters, the name-space clash between them.
3. **Body, per interaction** - role declarations, message and payload resolution, choice
   shape, recursion scoping, subprotocol calls.

Nothing is checked lazily: a file with five independent mistakes reports five diagnostics,
because stopping at the first one turns a review into a guessing game.

Every message below is the real text `scribblec` printed on the file shown. Nothing here is
paraphrased, and the exit code was 1 in each case.

## Module-level checks

### A protocol name is declared twice

```scribble
module c1;
global protocol P(role A, role B) { x() from A to B; }
global protocol P(role A, role B) { y() from A to B; }
```

```console
c1.scr: 3:1: well-formedness error: duplicate protocol name P
```

`do` resolves a callee by name, so two protocols with one name would make every call
ambiguous. The diagnostic points at the second declaration, which is the one to rename.

### A declared alias uses the reserved `__` prefix

```scribble
data <s> "e" from "f" as __hidden;
```

```console
c2.scr: 2:1: well-formedness error: name __hidden uses the reserved __ prefix
```

Double underscore names are reserved for generated code: the reference implementation uses
the same convention to mint names such as `P__Role` for local protocols, and a user alias
in that space could collide with one. For the same reason `__` is rejected on role names.

### A protocol reaches itself through `do`

```scribble
module cyc;
global protocol Q(role X, role Y) {
  a() from X to Y;
  do Q(X, Y);
}
```

```console
cyc.scr: 2:1: well-formedness error: do cycle Q -> Q: recursive subprotocols are not supported yet
```

This is a capability limit stated as a diagnostic rather than an accident: projection of a
recursive `do` needs a fixpoint over the call graph, which does not exist yet
([Roadmap](../roadmap.md)). The check builds the call graph, looks for a cycle by
depth-first search, and names the cycle it found. `rec`/`continue` is the supported way to
write a loop.

## Protocol-level checks

### Two roles with the same name

```scribble
global protocol P(role A, role A) { }
```

```console
d1.scr: 2:27: well-formedness error: duplicate role A in protocol P
```

Roles are the endpoints of every message, so a duplicate makes the body ambiguous.

### A parameter declared twice

```scribble
global protocol P<data D, data D>(role A, role B) { x() from A to B; }
```

```console
c4.scr: 2:27: well-formedness error: duplicate parameter D in protocol P
```

A `do` instantiates parameters by position, so a repeated name means two different types
could be bound to one identifier.

### A name is both a role and a parameter

```scribble
global protocol P<data R>(role R, role B) { }
```

```console
d2.scr: 2:1: well-formedness error: name R is declared both as a role and as a parameter
```

Both kinds of name appear in the same places in a body (a recipient and a payload element
look identical syntactically), so one namespace with no shadowing keeps resolution
unambiguous.

## Interaction-level checks

### A role used in the body is not declared

```scribble
global protocol P(role A, role B) { m() from A to C; }
```

```console
d4.scr: 2:37: well-formedness error: role C is not declared by this protocol
```

This applies to senders, receivers, choice subjects, `connect`/`disconnect`/`wrap`
arguments, and `do` role arguments. It is the most common mistake in a hand-written
protocol, usually a typo in a role name.

### A message is sent from a role to itself

```scribble
global protocol P(role A, role B) { x() from A to A; }
```

```console
c5.scr: 2:37: well-formedness error: message x() is sent from A to itself
```

A self-send is not an interaction: there is no other endpoint to receive it, and the
projection of such a node would be a send and a receive in one local protocol, which no
runtime can order.

### A receiver is listed twice

```scribble
global protocol P(role A, role B) { x() from A to B, B; }
```

```console
c6.scr: 2:37: well-formedness error: message x() has a duplicated recipient
```

Multicast is set-like: listing `B` twice says nothing new and would make the sender emit
the message twice under one interaction.

### A bare message name resolves to nothing

```scribble
global protocol P(role A, role B) { Nope from A to B; }
```

```console
c7.scr: 2:37: well-formedness error: message Nope is neither a signature parameter nor a declared signature
```

A bare name (no parentheses) must be a `sig` parameter of the protocol or a `sig` alias
declared in the module. The two legal answers are named in the message, so the fix is
mechanical.

### A payload element resolves to nothing

```scribble
global protocol P(role A, role B) { msg(Nope) from A to B; }
```

```console
bad3.scr: 3:7: well-formedness error: payload element Nope is neither a declared data type nor a data parameter
```

Payload elements may be declared data types or data parameters of the enclosing protocol.
Qualified names (`pkg.Type`) are left to the code generator, and delegated elements
(`Proto@Role`) get their own check below.

### A delegation names an unknown protocol or role

```scribble
global protocol Worker(role Client, role Worker) { w() from Client to Worker; }
global protocol P(role A, role B) { hire(Missing@B) from A to B; }
```

```console
c10.scr: 3:42: well-formedness error: delegation of unknown protocol Missing
```

and, with a protocol that exists and a role that does not:

```console
delbad.scr: 6:8: well-formedness error: delegation target role Nobody is not declared by protocol Worker
```

A delegated payload hands the receiver a channel into another protocol, so both halves have
to exist for the channel to mean anything.

## Choice checks

The two rules from [Choices and recursion](../getting-started/choices-and-recursion.md) are
enforced here, plus two structural ones.

### A choice with fewer than two branches

```scribble
global protocol P(role A, role B) { choice at A { m() from A to B; } }
```

```console
d3.scr: 2:37: well-formedness error: choice at A needs at least two branches
```

A one-branch choice is a no-op that reads like a decision; the grammar accepts it so that
this message can be printed instead of a parse error.

### An empty branch

```scribble
choice at A { one() from A to B; } or { }
```

```console
c9.scr: 2:37: well-formedness error: branch 2 of choice at A is empty
```

The deciding role must send something in every branch, otherwise the receiver has no way to
observe the choice.

### A branch does not begin with the subject

```scribble
choice at A {
  one() from B to C;
} or {
  two() from A to B;
}
```

```console
bad1.scr: 4:5: well-formedness error: branch 1 of choice at A does not start with a message from A
```

See [Choices and recursion](../getting-started/choices-and-recursion.md) for the trace
argument behind this rule.

### Two branches start with the same label

```scribble
choice at A {
  same() from A to B;
} or {
  same() from A to B;
}
```

```console
bad2.scr: 6:5: well-formedness error: choice at A has two branches starting with the same message label 'same'
```

Distinct labels are what make the branch recoverable by the receiver.

## Recursion checks

### A recursion variable is already in scope

```scribble
rec R { y() from A to B; rec R { z() from A to B; continue R; } }
```

```console
c8.scr: 2:79: well-formedness error: recursion variable R is already in scope
```

Shadowing would make `continue R` ambiguous, so nested `rec` blocks must use fresh names.

### `continue` with no enclosing `rec`

```scribble
global protocol P(role A, role B) { continue Nowhere; }
```

```console
bad5.scr: 3:3: well-formedness error: continue of Nowhere outside its rec block
```

A `continue` jumps to the top of a named loop; with no such loop in scope there is nowhere
to jump.

## Subprotocol checks

### `do` names an unknown protocol

```scribble
global protocol P(role A, role B) { do Missing(A, B); }
```

```console
bad4.scr: 3:3: well-formedness error: do refers to unknown protocol Missing
```

### `do` passes the wrong number of roles

```scribble
global protocol Login<data Cred>(role C, role S) { login(Cred) from C to S; }
global protocol Caller(role A) { do Login<String>(A); }
```

```console
arity.scr: 6:3: well-formedness error: do Login passes 1 role arguments but the protocol declares 2 roles
```

Role arguments are positional, so the count has to match, and `do Login(A, A)` is rejected
separately: `do Login passes a duplicated role argument`. The non-role arguments are counted
the same way, against the callee's parameter list.

## What is not checked, and why

- **Deadlock freedom beyond what projection implies.** Projection preserves each role's
  order, but a protocol whose parts can deadlock is not detected here; the reference
  implementation performs additional checks and the [roadmap](../roadmap.md) tracks that.
- **Reachability.** A `rec` whose body can never be entered, or a branch that no execution
  reaches, is accepted.
- **Payload type well-formedness.** `pkg.Type` is carried through unresolved, because the
  mapping from Scribble names to language types belongs to the code generator.
- **Import resolution.** `import` is parsed and kept, not followed, so names from another
  module are not visible: [Roadmap](../roadmap.md).

Every one of the above is a place where the implementation is allowed to be silent rather
than wrong, and each appears on the deviations or roadmap page so that a reader is not left
to discover it by experiment.
