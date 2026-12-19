# Choices and recursion

Two constructs make a protocol more than a fixed list of messages: a **choice**, where one
role decides between alternatives, and **recursion**, where the conversation repeats. Both
are where projection stops being a mechanical rewrite, so this page walks through what each
one does to the local protocols.

## A choice belongs to exactly one role

```scribble
choice at Buyer {
  accept(Int) from Buyer to Seller;
} or {
  counter(Int) from Buyer to Seller;
  continue Round;
}
```

`choice at Buyer` names the role that decides. The branches are blocks; the first branch is
introduced by `choice at` and each later one by `or`. Inside the branches the deciding role
sends a different message, which is what makes the choice visible to the other side.

There are two rules, and both exist so that the receiver can tell the branches apart:

1. **Every branch starts with an interaction from the subject.** If a branch began with
   somebody else's message, the deciding role would not be deciding anything there.
2. **The first interactions of the branches carry distinct labels.** If two branches begin
   with the same message, the receiver cannot know which branch it is in, and the local
   protocols would be ambiguous.

Here is the first rule failing:

```scribble
choice at A {
  one() from B to C;      // branch does not start with a message from A
} or {
  two() from A to B;
}
```

```console
$ scribblec check bad.scr
bad.scr: 4:5: well-formedness error: branch 1 of choice at A does not start with a message from A
```

and the second:

```scribble
choice at A {
  same() from A to B;
} or {
  same() from A to B;
}
```

```console
$ scribblec check bad.scr
bad.scr: 6:5: well-formedness error: choice at A has two branches starting with the same message label 'same'
```

## What a choice looks like from each side

For the deciding role, the choice survives as a choice, because that role has to pick:

```scribble
choice at Buyer {
  accept(Int) to Seller;
} or {
  counter(Int) to Seller;
}
```

For everyone else it becomes a choice whose branches all start with a receive from the
subject. That is not a courtesy to the reader: the local protocol must describe a
program that waits for one of several messages from one peer. In the negotiation example
the seller gets:

```scribble
choice at Buyer {
  accept(Int) from Buyer;
} or {
  counter(Int) from Buyer;
}
```

The subject is still recorded (`at Buyer`) because a runtime monitor or a code generator
wants to know who is choosing, even in the copy where this role is not the chooser.

Projection enforces the "observable from here" part. If the module bypasses the check and
a branch does not begin with a receive from the subject for some role, projecting onto that
role raises:

```text
projection error: choice at A: branch for role C begins with an interaction that C does
not observe from A, so the local choice is not well defined
```

`scribblec` never reaches that state, because it validates first; the error exists for
library callers who project without validating, which is legal.

## Recursion is a loop with a name

```scribble
rec Round {
  quote(Int) from Seller to Buyer;
  choice at Buyer {
    accept(Int) from Buyer to Seller;
  } or {
    counter(Int) from Buyer to Seller;
    continue Round;
  }
}
```

`rec Round { ... }` opens a loop; `continue Round;` jumps back to the top of it. A
`continue` must sit inside the `rec` that names it, which is checked:

```console
$ scribblec check bad.scr
bad.scr: 3:3: well-formedness error: continue of Nowhere outside its rec block
```

Two variables with the same name in nested `rec` blocks are rejected as well, so a
`continue` never has two candidates.

## A loop one role is not in disappears from that role's protocol

This is the subtle part. Take a module where two roles talk in a loop and a third only
takes part before and after it:

```scribble
global protocol Broadcast(role Src, role One, role Two, role Watcher) {
  announce(String) from Src to One, Two;
  rec Loop {
    tick(Int) from One to Two;
    continue Loop;
  }
  close() from Src to Watcher;
}
```

`Watcher` never sends or receives inside the loop, so a loop in the watcher's local
protocol would be a loop around nothing. Projection drops it, together with the
`continue` that refers to it:

```console
$ scribblec project --protocol Broadcast --role Watcher examples/multicast.scr
local protocol Broadcast__Watcher(role Watcher) {
  close() from Src;
}
```

The implementation decides this by projecting the body twice: once with the recursion
variable provisionally dropped, to ask "does this role do anything in here at all?", and
again with it kept if the answer is yes. The probe matters, because the `continue` inside
the body would otherwise make every body look non-empty. The reasoning is written out on
[How projection works](../internals/projection.md).

## Putting it together

The full negotiation example, checked and projected, is in the repository as
[`examples/negotiation.scr`](https://github.com/mycr0ft/scribble-py/blob/main/examples/negotiation.scr).
The thing to notice when you read its two projections side by side is that the recursion
variable keeps its name and the choices keep their subject, so a diff of the global
protocol against either local one is a readable diff.

Next: [subprotocols and delegation](subprotocols.md), where a protocol calls another one.
