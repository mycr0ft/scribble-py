# Scribble protocols, in Python

Scribble is a language for describing **protocols between several parties**. You write
the protocol once, from the point of view of an outside observer, and a tool tells each
party exactly which messages it sends, which it receives, and in what order.

This site is the documentation for `scribble-py`, a Python implementation of the Scribble
language: parser, name resolution, well-formedness checks, and projection.

## A protocol, and what it becomes

Here is a price negotiation between a buyer and a seller. The file is
[`examples/negotiation.scr`](https://github.com/mycr0ft/scribble-py/blob/main/examples/negotiation.scr):

```scribble
module negotiation;

data <schema> "builtins.int" from "python:builtins" as Int;
data <schema> "builtins.str" from "python:builtins" as String;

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

The global protocol is the whole conversation. The two lines below are what the two
programmers actually need: the protocol projected onto the role their program plays.

=== "Buyer"

    ```scribble
    local protocol Negotiation__Buyer(role Buyer) {
      rec Round {
        quote(Int) from Seller;
        choice at Buyer {
          accept(Int) to Seller;
        } or {
          counter(Int) to Seller;
          continue Round;
        }
      }
      choice at Seller {
        done() from Seller;
      } or {
        sorry() from Seller;
      }
    }
    ```

=== "Seller"

    ```scribble
    local protocol Negotiation__Seller(role Seller) {
      rec Round {
        quote(Int) to Buyer;
        choice at Buyer {
          accept(Int) from Buyer;
        } or {
          counter(Int) from Buyer;
          continue Round;
        }
      }
      choice at Seller {
        done() to Buyer;
      } or {
        sorry() to Buyer;
      }
    }
    ```

Read the two locals side by side and you see the whole point of the language: the buyer
chooses between accepting and countering, so the buyer's local protocol contains a
`choice at Buyer` that *branches*. The seller does not choose at that point; the seller
waits, so the same choice appears in the seller's local protocol as two receives from the
buyer. Later the seller decides `done` or `sorry`, and the buyer's copy turns into two
receives from the seller. Neither party can send a message the other side is not expecting
at that point, because both sides were derived from the same global protocol.

## Quick start

```console
$ uv tool install scribble-py        # or: pip install scribble-py
$ scribblec check examples/negotiation.scr
$ scribblec project --protocol Negotiation examples/negotiation.scr
```

In Python:

```python
import scribble

module = scribble.parse_file("examples/negotiation.scr")
for error in scribble.validate(module):
    print(error)

buyer = scribble.project(module, "Negotiation", "Buyer")
print(buyer.name)  # Negotiation__Buyer
print(len(buyer.block.items))  # 2: the recursion, then the final choice
```

## What this implementation does today

| Stage | State |
| --- | --- |
| Parse the Scribble surface language (modules, declarations, global protocols, message transfers, multicast, choice, recursion, `do`, `connect`/`disconnect`/`wrap`) | works |
| Resolve names: roles, parameters, signatures, payload types, delegated payloads | works |
| Check well-formedness: choice shape and determinism, recursion scoping, subprotocol arity, `do` cycles | works, with a diagnostic per problem |
| Project a global protocol onto every role | works |
| Pretty-print, round-trip cleanly | works |
| Local protocol to extended finite state machine | [planned](roadmap.md) |
| Code generation, runtime, monitors | [planned](roadmap.md) |

Two things are deliberately not finished, and the [deviations page](design/deviations.md)
says why in each case: `wrap` and `disconnect` parse but do not project, and a protocol
that reaches itself through `do` is rejected rather than approximated.

## Where to go next

- New to session types? Start with [Your first protocol](getting-started/first-protocol.md),
  which builds the example above one line at a time.
- Want the rules? The [language reference](language/reference.md) covers every construct
  the parser accepts, and [How checks work](internals/checks.md) shows each check failing
  on a real file, with the exact message it prints.
- Want the theory or the other tools? [People and tools around
  Scribble](ecosystem/landscape.md) lists the research groups, the implementations, and
  the papers, with links.
- Wondering why this exists at all? [Why another
  implementation](ecosystem/history.md).

## Licence

MPL-2.0. The Scribble language and its reference implementation, `scribble-java`, are the
work of the Scribble authors and are Apache-2.0; see [NOTICE](https://github.com/mycr0ft/scribble-py/blob/main/NOTICE)
for exactly what was and was not reused.
