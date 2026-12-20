# Roadmap

The canonical copy of this page is [ROADMAP.md](https://github.com/mycr0ft/scribble-py/blob/main/ROADMAP.md)
in the repository, because a roadmap that lives only in rendered docs rots quietly. This
page says what each milestone is and why it comes in this order.

## 1. Local protocol to EFSM

Everything downstream wants the same intermediate form: a set of states, transitions labelled
`(send, message)` or `(receive, message)`, accepting states, and recursion resolved into back
edges.

Why first: a monitor is an EFSM interpreter, code generation is an EFSM walk, and the
runtime's endpoint is an EFSM with a transport attached.

Done: stable state names (`Negotiation__Buyer_4`, loop heads named after their `rec`
variable), accepting-state detection including loops that only exit through a choice,
`to_dot` for review, and the two conditions worth reporting on a machine
(`nondeterminism()`, `decisions()`). See [From protocol to machine](internals/efsm.md).

Remaining: payload types carried on transition labels, `do` calls inlined rather than one
opaque edge, and a state-count table asserted for every example role.

## 2. Session runtime

- endpoint API: `send`, `recv`, driven by the local protocol
- transports: in-memory channels first, then asyncio streams
- runtime monitors: refuse a send the protocol does not allow, refuse a receive that does not
  match the expected label
- a trace-level monitor that checks a whole conversation against the global protocol, which
  is what a test suite actually wants

## 3. Code generation

- per-role Python skeletons from the EFSM
- payload type mapping from `data <schema> ... as Alias`
- generated code that keeps projection output reviewable in a diff

## 4. Language coverage

- `wrap` and `disconnect` projection, which needs connection state
  ([Deviations](design/deviations.md))
- recursive `do`, with the fixpoint over the call graph
- `interruptible` blocks
- `local` protocol declarations parsed from source, not only generated
- imports resolved across modules
- `aux` and `explicit` carried into verification

## 5. Verification beyond projection

- session subtyping, so a role can be implemented by a program with a more permissive
  protocol than the projection
- deadlock-freedom checked on the global protocol as written, rather than assumed from
  projection
- conformance testing: an implementation checked against its local EFSM

## 6. Packaging

- PyPI trusted publishing on tag
- a `scribblec` wheel smoke test in CI
- docs deployed on every push to `main`

The last item is done: this site is built and published by GitHub Actions on every push.

## How to read the ordering

Each milestone is a prerequisite for the next in a concrete way, not by preference:

- EFSM before runtime, because a runtime without a machine to interpret is a message bus
  with opinions.
- Runtime before code generation, because generated code that cannot be run against a
  monitor is generated code nobody has tested.
- Coverage before verification, because checking `wrap` needs a model of connections before
  it can be checked.

The one thing deliberately last is session subtyping: it changes what a correct
implementation is allowed to be, and adopting it before there is anything to run would
re-litigate every test.
