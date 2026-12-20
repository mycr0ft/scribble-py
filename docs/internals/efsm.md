# From local protocol to machine

A local protocol says what a role does. A machine says in what order, as a graph of states
and labelled edges. The graph is what a monitor interprets, what a code generator walks,
and what a systems engineer can put in a model, so it is the first thing on the
[roadmap](../roadmap.md) and now the first thing that exists:
[`efsm.py`](https://github.com/mycr0ft/scribble-py/blob/main/src/scribble/efsm.py).

```python
import scribble
from scribble.efsm import from_module

module = scribble.parse_file("examples/negotiation.scr")
machine = from_module(module, "Negotiation", "Buyer")
print(len(machine.states), len(machine.transitions))  # 9 10
print(machine.accepting())  # ('Negotiation__Buyer_8',)
print(machine.decisions())  # where this role chooses
print(machine.to_dot())  # draw it
```

## The rules

Write \(\mathcal{E} = (S, s_0, \delta, F)\) for the machine of local protocol \(L\) for
role \(r\). States are the program points of \(L\), one per boundary between interactions;
\(s_0\) is the point before the first interaction; \(F\) is the set of points at which
\(L\) has ended. Transitions carry one of three labels:

\[
\delta \subseteq S \times \bigl(\{\text{send}\} \times \text{Peer} \times M
\;\cup\; \{\text{recv}\} \times \text{Peer} \times M
\;\cup\; \{\tau\}\bigr) \times S
\tag{E1}
\]

\(\tau\) is an internal move with no interaction. It is not decoration: it is how a branch
rejoins the rest of the protocol and how a `rec` block is left, and a machine that omitted
it would have to pretend that two synchronised points are the same point.

Construction is a continuation-passing walk over the local protocol:

\[
\mathrm{build}([\;], s) = s \qquad
\mathrm{build}(i :: \mathit{rest}, s) = \mathrm{build}(\mathit{rest}, \mathrm{step}(i, s))
\tag{E2}
\]

with \(\bot\) for "this path does not continue", which is what a branch ending in
`continue` produces:

\[
\mathrm{step}(\text{continue } X, s) = \bot, \qquad \delta \ni s \xrightarrow{\tau} h_X
\tag{E3}
\]

That is the whole of it. Message transfers become one edge; a choice builds every branch
from the same state and joins their exits; a `rec` block's entry state is the loop head,
`continue` is a back edge, and the body's ordinary exit is the exit of the loop, so no extra
state is invented there.

## Worked example

`Negotiation` for `Buyer`, as the tests assert it (`tests/test_efsm.py`):

| From | Label | To |
| --- | --- | --- |
| `s_buyer_0` | τ (enter the loop) | `s_buyer_Round` |
| `s_buyer_Round` | `?quote@Seller` | `s_buyer_2` |
| `s_buyer_2` | `!accept@Seller` | `s_buyer_3` |
| `s_buyer_2` | `!counter@Seller` | `s_buyer_4` |
| `s_buyer_4` | τ (back edge) | `s_buyer_Round` |
| `s_buyer_3` | τ (join) | `s_buyer_5` |
| `s_buyer_5` | `?done@Seller` | `s_buyer_6` |
| `s_buyer_5` | `?sorry@Seller` | `s_buyer_7` |
| `s_buyer_6`, `s_buyer_7` | τ (join) | `s_buyer_8` |

`s_buyer_8` is accepting, and the machine has exactly one accepting state, which is what a
finite conversation should look like.

## Two conditions, and only one of them is a defect

**Determinism.** No state may have two outgoing receives with the same label: a receiver
that cannot tell two messages apart cannot decide which branch it is in. `nondeterminism()`
reports those states, and on a validated module it is always empty, because the checker
already rejects such a global protocol. It exists so that a caller who projects without
validating finds out here rather than in a monitor.

**Decisions.** A state with two or more outgoing sends is the opposite of a defect: it is
the role choosing. `decisions()` reports those states, and in `Negotiation` the buyer
decides between `accept` and `counter` while the seller decides between `done` and `sorry`.
A runtime needs an API for exactly this: the application picks one of the enabled sends, and
the monitor then refuses anything else.

## Limits, stated

- A `do` call is one opaque edge labelled with the callee's name. Instantiating the callee's
  machine is a product construction with role renaming, which is the next step.
- Payload types are not carried on edges yet. They are on the `Message` node, so the
  information is there; what is missing is a decision about how to name a typed message on a
  transition label.
- `wrap` and `disconnect` do not appear, because projection skips them
  ([Deviations](../design/deviations.md)).

## Where this goes

The machine is the input to three things: a session runtime that refuses sends the current
state does not allow, a code generator that emits a skeleton per role, and a SysML v2 model
of the protocol for systems engineering work. The last of those is a prototype at
[`protocol-to-sysml`](https://github.com/mycr0ft/protocol-to-sysml), which emits these
machines, and the agent protocols of Concordat, as SysML v2 state machines.
