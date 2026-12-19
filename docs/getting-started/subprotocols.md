# Subprotocols and delegation

Real protocols are rarely one flat conversation. A login protocol appears inside a
delegation protocol, a payment subflow appears inside a checkout, and a payload sometimes
turns out to be a channel someone else should talk on. Scribble has `do` for the first and
`Proto@Role` for the second.

## `do`: calling a protocol

```scribble
global protocol Login<data Cred>(role C, role S) {
  login(Cred) from C to S;
  ok() from S to C;
}

global protocol Delegating(role Client, role Server, role IdP) {
  req() from Client to Server;
  do Login<String>(Server, IdP);
  done() from Server to Client;
}
```

`do Login<String>(Server, IdP)` means: run `Login`, with its data parameter `Cred`
instantiated as `String`, and its roles `C` and `S` played by `Server` and `IdP`. The
non-role arguments go in angle brackets, the role arguments in parentheses, in the order
the callee declares them.

The arity is checked in both directions, because both mistakes are easy:

```console
$ scribblec check bad.scr
bad.scr: 3:3: well-formedness error: do refers to unknown protocol Missing
$ scribblec check bad2.scr
bad2.scr: 3:3: well-formedness error: do Login passes 1 role arguments but the protocol declares 2 roles
```

A duplicated role argument is rejected too: `do Login(Server, Server)` would ask one
participant to play both parts of a two-party conversation.

## What projection does with a call

A `do` that a role does not take part in vanishes from that role's local protocol, and a
role that does take part gets a call to the corresponding local protocol of the callee,
with the roles renamed to the argument names. The three projections of `Delegating` show
both cases at once:

```scribble
# Client: not in the call, so only the surrounding messages
local protocol Delegating__Client(role Client) {
  req() to Server;
  done() from Server;
}

# Server: plays C in Login, so it calls the callee's Server-side local protocol
local protocol Delegating__Server(role Server) {
  req() from Client;
  do Login(Server, IdP);
  done() to Client;
}

# IdP: only exists inside the call
local protocol Delegating__IdP(role IdP) {
  do Login(Server, IdP);
}
```

The callee's own local protocols are generated from the callee, so `Login__Server` and
`Login__IdP` exist as well, and the `do` in the caller is a reference to them. That is why
the role arguments are carried into the local node: a generated stub for `Server` needs to
know which concrete role plays `C` in this instantiation.

## Delegation: a channel inside a message

Occasionally the right thing to send is not data but a participant. The payload element
`Proto@Role` says "a channel on which the receiver may speak to the role `Role` of protocol
`Proto`":

```scribble
global protocol Setup(role Client, role Broker, role Worker) {
  hire(Worker@Client) from Broker to Client;
  go() from Client to Worker;
}
```

The checker resolves both halves: `Worker` must be a protocol declared in the module, and
`Client` must be one of its roles. With the `Worker` protocol declared above the one that
uses it, a wrong target role reads:

```console
$ scribblec check delbad.scr
delbad.scr: 6:8: well-formedness error: delegation target role Nobody is not declared by protocol Worker
```

Projection treats a delegated payload as an ordinary payload element of the message that
carries it. The difference shows up when code generation arrives, where the element is
typed as a channel rather than as data.

## Recursive subprotocols are rejected, on purpose

A protocol that reaches itself through `do` is legal Scribble and useful (an `Aux`-style
loop where a supervisor keeps calling a worker), but projecting it means solving a
fixpoint over the call graph. This implementation does not do that yet, and says so rather
than looping forever or producing a partial answer:

```console
$ scribblec check self.scr
self.scr: 2:1: well-formedness error: do cycle Q -> Q: recursive subprotocols are not supported yet
```

Recursion through `rec` and `continue` is unaffected and is the recommended way to write a
loop today. The [roadmap](../roadmap.md) tracks the `do`-cycle case, which needs the local
protocols to be emitted before the calls can be resolved.

Next: the [language reference](../language/reference.md) for everything the parser accepts,
or [How checks work](../internals/checks.md) for the full list of diagnostics.
