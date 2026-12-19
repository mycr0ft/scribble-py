# How projection works

Projection answers one question: given the global protocol \(G\) and a role \(r\), what is
the sequence of sends and receives that a process playing \(r\) must perform?

The implementation is [`projection.py`](https://github.com/mycr0ft/scribble-py/blob/main/src/scribble/projection.py).
This page states the rules it applies, shows the case that is easy to get wrong, and says
what would count as a defect. The same rules, with the same tags, are in that module's
docstring, so the equation a reader disagrees with sits next to the code that applies it;
`tests/test_docs.py` fails if either copy loses a rule.

## The rules, stated

Write \(G\) for the global block and \(r\) for the role being projected. \(\pi_r(G)\)
denotes the local protocol. For a message transfer:

\[
\pi_r\bigl(p \to \vec{q} : m\bigr) =
\begin{cases}
m \text{ to each } q \in \vec{q} & r = p \\[2pt]
m \text{ from } p & r \in \vec{q} \\[2pt]
\varepsilon & \text{otherwise}
\end{cases}
\tag{P1}
\]

\(\varepsilon\) is the empty sequence. A multicast therefore becomes several sends for the
sender and exactly one receive for each recipient, which is the asymmetry the runtime has
to respect.

For a choice with subject \(s\) and branches \(G_1 \dots G_n\):

\[
\pi_r\bigl(\text{choice at } s\ \{G_1\} \text{ or } \dots \text{ or } \{G_n\}\bigr) =
\begin{cases}
\text{choice at } s\ \{\pi_r(G_1)\} \dots \{\pi_r(G_n)\} & r = s \\[2pt]
\text{choice at } s\ \{\pi_r(G_1)\} \dots \{\pi_r(G_n)\} & r \ne s,\ \text{all } \pi_r(G_i) \text{ begin with a receive from } s \\[2pt]
\varepsilon & \text{all } \pi_r(G_i) = \varepsilon
\end{cases}
\tag{P2}
\]

The first two cases produce the same shape, which is why the rendered local protocol keeps
`at s`: a monitor needs to know who chooses even in the copy where this role does not.

The middle condition is the one worth defending. Suppose \(r \ne s\) and some branch
\(\pi_r(G_i)\) starts with something other than a receive from \(s\). Then \(r\) cannot
tell which branch it is in, because the first thing it observes is not the choice. The
local protocol would have to either guess or wait for a message that a different branch
would never send. The implementation raises instead:

```text
projection error: choice at A: branch for role C begins with an interaction that C does not
observe from A, so the local choice is not well defined
```

`scribblec` never reaches this, because validation rejects such a protocol first. The check
exists for callers who use the library and project without validating.

For recursion:

\[
\pi_r(\text{rec } X\ \{G\}) =
\begin{cases}
\text{rec } X\ \{\pi_r(G)\} & \text{the probe } \pi_r[\,X \text{ dropped}\,](G) \text{ is non-empty} \\
\varepsilon & \text{otherwise}
\end{cases}
\tag{P3}
\]

and for a `continue`:

\[
\pi_r(\text{continue } X) = \begin{cases} \varepsilon & X \text{ dropped} \\ \text{continue } X & \text{otherwise} \end{cases}
\tag{P4}
\]

## Why P3 needs a probe

The obvious implementation of P3 projects the body, keeps the loop if the result is
non-empty, and drops it otherwise. That implementation is wrong, and the failure is silent.

Consider the multicast example. `Watcher` does nothing inside the loop except reach the
`continue`:

```scribble
rec Loop {
  tick(Int) from One to Two;
  continue Loop;
}
```

Projecting the body for `Watcher` gives: the transfer is skipped (E1, third case), and the
`continue` is kept, because at that moment `Loop` has not been dropped. The body is
therefore the single node `continue Loop`, which is non-empty, so the loop survives. The
result is a watcher whose protocol loops forever doing nothing, and no diagnostic is
printed.

The implementation instead projects the body **twice**: once with \(X\) provisionally in the
dropped set, to ask "does \(r\) do anything in here other than continue?", and again with
the answer known. For `Watcher` the probe is empty, the loop and its `continue` are dropped,
and the local protocol is just the closing message:

```console
$ scribblec project --protocol Broadcast --role Watcher examples/multicast.scr
local protocol Broadcast__Watcher(role Watcher) {
  close() from Src;
}
```

**What would falsify this**: a role that genuinely acts inside a loop but whose projection
comes out empty, so the loop and its messages vanish; or the opposite, a role with nothing
but a `continue` in the body that keeps a loop doing nothing. The first is caught by
`test_recursion_variable_names_are_preserved`, which requires the `Loop` variable in
`examples/rpc.scr` to survive projection onto both `Client` and `Server`, and by the buyer
and seller tests on `Negotiation`, which require `Round` to survive for both. The second is
caught by `test_role_outside_loop_has_no_recursion`.

## Subprotocol calls

A `do P(a_1, \dots, a_n)` is projected for role \(r\) by finding \(r\) in the role arguments:

\[
\pi_r(\text{do } P(\vec{a})) = \begin{cases}
\text{do } P(\vec{a}) & \exists i.\ a_i = r \\
\varepsilon & \text{otherwise}
\end{cases}
\tag{P5}
\]

The call is kept with its original role arguments rather than rewritten to a single name,
because the callee's local protocols are generated separately and the mapping from callee
roles to caller roles is what connects them. `Delegating` shows both outcomes:

```scribble
local protocol Delegating__Client(role Client) {
  req() to Server;
  done() from Server;
}

local protocol Delegating__Server(role Server) {
  req() from Client;
  do Login(Server, IdP);
  done() to Client;
}
```

Inside the callee's own projection the role names are renamed through the argument mapping,
so a message that `Login` writes as `from C to S` appears as `from Server to IdP` in the
caller's instantiation. Nesting composes the mappings left to right: `A` calls `B` calls `C`,
and a role in `C` is renamed by `B`'s mapping and then by `A`'s.

## Worked example, all roles

Global protocol, from [`examples/negotiation.scr`](https://github.com/mycr0ft/scribble-py/blob/main/examples/negotiation.scr):

```scribble
global protocol Negotiation(role Buyer, role Seller) {
  rec Round {
    quote(Int) from Seller to Buyer;
    choice at Buyer {
      accept(Int) from Buyer to Seller;
    } or {
      counter(Int) from Buyer to Seller;
      continue Round;
    }
  }
  choice at Seller {
    done() from Seller to Buyer;
  } or {
    sorry() from Seller to Buyer;
  }
}
```

| Global | \(\pi_{\text{Buyer}}\) | \(\pi_{\text{Seller}}\) |
| --- | --- | --- |
| `quote` Seller to Buyer | `quote(Int) from Seller` | `quote(Int) to Buyer` |
| `choice at Buyer` | `choice at Buyer` with sends | `choice at Buyer` with receives |
| `accept` Buyer to Seller | `accept(Int) to Seller` | `accept(Int) from Buyer` |
| `counter` Buyer to Seller | `counter(Int) to Seller` | `counter(Int) from Buyer` |
| `continue Round` | kept | kept |
| `choice at Seller` | `choice at Seller` with receives | `choice at Seller` with sends |
| `done` Seller to Buyer | `done() from Seller` | `done() to Buyer` |

Neither local protocol contains a message the other side is not expecting at that point:
that is the property projection is supposed to buy, and the reason a `receive` in one
projection always has a matching `send` in another.

## Connection interactions

`connect`, `disconnect` and `wrap` are handled by returning \(\varepsilon\) for every role,
which is a stand-in rather than a decision: they change which connections exist, so
projecting them means carrying a connection graph through the projection state. Doing it
badly would be worse than leaving it out, and the
[deviations page](../design/deviations.md) records the gap.

## What the tests hold

- Round trip: `pretty(parse(pretty(G))) == pretty(G)` for every example, so nothing is lost
  between the tree and the text.
- Loop dropping: `Watcher` in `examples/multicast.scr` has no `rec`
  (`test_role_outside_loop_has_no_recursion`).
- Loop keeping: `Round` survives for both `Buyer` and `Seller` in `Negotiation`
  (`test_negotiation_buyer`, `test_negotiation_seller_sees_choice_as_receives`).
- Subprotocol participation: `Delegating__Client` has no `do`, `Delegating__Server` has one
  between its two messages, `Delegating__IdP` has only a `do`
  (`test_subprotocol_call_only_for_participating_roles`).
- Shape of a merged choice: every branch of the seller's local choice begins with a receive
  from the buyer, which is the property (P2) is there to guarantee.
