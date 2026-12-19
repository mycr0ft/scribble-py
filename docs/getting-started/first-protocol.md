# Your first protocol

This page builds a protocol one line at a time, checking as we go, and ends with the two
local protocols the roles have to implement. Everything here is a real transcript: the
commands are the ones in the repository and the output is what they print.

## A file has a module name

```scribble
module hello;
```

Every file declares the module it contains. A module is the unit of compilation and the
unit an `import` refers to; a dotted name (`module org.example.hello;`) is allowed. Nothing
else works until this line is there, which is why the diagnostic for a missing module
points at column 1.

## Declaring the data types you will send

```scribble
data <schema> "builtins.int" from "python:builtins" as Int;
```

A payload type has to be declared before a message can mention it. The declaration says
three things: a schema kind, the external name of the type, and the source that defines
it, plus the alias the protocol will use. The names in quotes are opaque to the checker;
they are there so that a code generator can map `Int` to a real language type later. For
now the only part that matters is the alias, `Int`.

`sig` declares a message signature the same way, for the case where several messages share
one shape and you would rather name it once:

```scribble
sig <schema> "urn:example:req" from "lib://sigs" as Req;
```

## The protocol header names the roles

```scribble
global protocol Hello(role Client, role Server) {
}
```

`global protocol` says this is the whole conversation, seen from outside. `Hello` is its
name, `(role Client, role Server)` are the participants, and the braces hold the
interactions. Two roles are enough for a client and a server; a single role is legal but
useless, and a protocol with no interactions is legal but does nothing. Both are worth
knowing because they are how you start a file you have not written yet.

Roles may also take parameters, which is how a protocol is reused with different payload
types:

```scribble
global protocol Echo<data T>(role A, role B) {
  ping(T) from A to B;
  pong(T) from B to A;
}
```

Here `T` is a data parameter: it behaves like a declared data type inside the body, and a
later `do` can instantiate it with a concrete type.

## An interaction names a message, a sender and receivers

```scribble
  ping(String) from Client to Server;
```

Read it aloud: the message `ping` carrying one payload element of type `String` travels
from `Client` to `Server`. The message is written like a function call, and the part before
the parentheses is the **operator** (the message label). `ping()` with empty parentheses is
a message with no payload; `()` alone with no operator is legal too and renders as `()`.

More than one recipient means a multicast:

```scribble
  tick(Int) from Client to Server, Monitor;
```

That is one interaction with two recipients: the sender transmits once to each. In the
local protocols this shows up as two sends for the client and one receive each for the
server and the monitor, which is exactly the asymmetry multicast creates.

Let us check the file so far:

```console
$ scribblec check hello.scr
$ echo $?
0
```

Silence and exit code 0 mean clean. Ask for confirmation with `-v` if you prefer:

```console
$ scribblec check -v hello.scr
hello.scr: ok
```

## Breaking it on purpose

The checks exist to catch the mistakes that are expensive to find later, so it is worth
seeing one. Delete the declaration of `String` and send it anyway:

```console
$ scribblec check bad.scr
bad.scr: 3:7: well-formedness error: payload element String is neither a declared data type nor a data parameter
```

The message names the problem, the file position says where, and the phrasing tells you the
two things a payload name may be: a declared data type or a parameter of the protocol. The
fix is one of the two legal answers, and the diagnostic says which.

Every check is documented with its own failing example on [How checks
work](../internals/checks.md).

## Projecting onto the roles

The global protocol answers "what happens"; each programmer needs "what do I do". That is
projection:

```console
$ scribblec project --protocol Hello hello.scr
local protocol Hello__Client(role Client) {
  ping(String) to Server;
}

local protocol Hello__Server(role Server) {
  ping(String) from Client;
}
```

Two lines, one send, one receive, from one interaction. The local protocol keeps the
message and the payload, drops the sender from the client's view and the receiver from the
server's view, and says which peer is at the other end.

In Python the same thing, with the AST in hand:

```python
import scribble

module = scribble.parse_file("hello.scr")
client = scribble.project(module, "Hello", "Client")
print(client.name)  # Hello__Client
print(client.block.items[0])  # LSend(message=..., peer='Server', ...)
```

`LSend` and `LRecv` are the local interaction nodes; the [pipeline
page](../internals/pipeline.md) shows the whole node vocabulary.

## The complete file

```scribble
module hello;

data <schema> "builtins.str" from "python:builtins" as String;

global protocol Hello(role Client, role Server) {
  ping(String) from Client to Server;
  pong(String) from Server to Client;
}
```

```console
$ scribblec check -v hello.scr
hello.scr: ok
$ scribblec project --protocol Hello hello.scr
local protocol Hello__Client(role Client) {
  ping(String) to Server;
  pong(String) from Server;
}

local protocol Hello__Server(role Server) {
  ping(String) from Client;
  pong(String) to Client;
}
```

Next: [choices and recursion](choices-and-recursion.md), where the two local protocols
start to differ in shape and not just in direction.
