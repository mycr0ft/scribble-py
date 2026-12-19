# Reading list

Ordered so that each entry only needs the ones above it. Every link was checked when this
page was written; author lists and venues come from the DOI metadata, not from memory.

## Start here

**A Very Gentle Introduction to Multiparty Session Types** — Mobility Reading Group, Oxford.
[PDF](http://mrg.cs.ox.ac.uk/publications/a-very-gentle-introduction-to-multiparty-session-types/main.pdf)

The tutorial to read first if you have never met session types. It builds from "a protocol
is a conversation" to global and local types without assuming process calculus. Everything
in the [getting started](../getting-started/first-protocol.md) section of this site is a
worked exercise on top of it.

## The language

**Nobuko Yoshida, Raymond Hu, Rumyana Neykova, Nicholas Ng. The Scribble Protocol Language.**
LNCS, 2014. [doi:10.1007/978-3-319-05119-2_3](https://doi.org/10.1007/978-3-319-05119-2_3)

The definition of the language: syntax, the well-formedness conditions, and the projection
rules this implementation follows. If you want to know whether a file that this tool accepts
*should* be accepted, this is the document that decides.

The syntax itself, in tutorial form, is the
[Scribble language guide](https://github.com/scribble/scribble-language-guide)
(Apache-2.0, last pushed 2016-10-16).

## The theory underneath

**Kohei Honda, Nobuko Yoshida, Marco Carbone. Multiparty asynchronous session types.**
POPL 2008. [doi:10.1145/1328438.1328472](https://doi.org/10.1145/1328438.1328472)

Where multiparty session types start: global types, projection, and the deadlock-freedom
result. Dense, and worth reading second rather than first.

**Alceste Scalas, Nobuko Yoshida. Less is more: multiparty session types revisited.**
PACMPL (POPL) 2019. [doi:10.1145/3290343](https://doi.org/10.1145/3290343)

A simplification of the theory that keeps the guarantees, and the basis of the
[mpstk](https://github.com/alcestes/mpstk) toolkit. Read this if you have read the POPL 2008
paper and found the machinery heavier than the idea.

## Runtime, monitoring, and the practical papers

**Rumyana Neykova, Nobuko Yoshida. Multiparty Session Actors.**
LMCS 13(1:17), 2017. [doi:10.23638/lmcs-13(1:17)2017](https://doi.org/10.23638/lmcs-13(1:17)2017)

How a projected protocol becomes an actor that checks its own conformance at run time. This
is the paper behind the Erlang line of work.

**Rumyana Neykova, Laura Bocchi, Nobuko Yoshida. Timed runtime monitoring for multiparty
conversations.** Formal Aspects of Computing, 2017.
[doi:10.1007/s00165-017-0420-8](https://doi.org/10.1007/s00165-017-0420-8)

What changes when messages have deadlines, which is where monitoring stops being a pure
trace check.

**Saverio Giallorenzo, Fabrizio Montesi, Marco Peressotti. Choral: Object-oriented
Choreographic Programming.** TOPLAS, 2024.
[doi:10.1145/3632398](https://doi.org/10.1145/3632398)

The current state of the art in compiling a choreography to per-role code, and a good
antidote to thinking projection is the only way to do it.

## Tools to read code from

- [scribble-java](https://github.com/scribble/scribble-java) — the reference implementation,
  Apache-2.0. Start with `scribble-core` (projection) and `scribble-parser` (the ANTLR
  grammar).
- [mpstk](https://github.com/alcestes/mpstk) — a smaller, readable implementation of the
  theory in Scala.
- [choral-lang/choral](https://github.com/choral-lang/choral) — an alternative compilation
  strategy, with a standard library.
- [Mungo](https://www.dcs.gla.ac.uk/research/mungo/) — Scribble into Scala typestates.
- [STMonitor](https://chrisbartoloburlo.github.io/stmonitor/index.html) — session type to
  Scala monitor, with the papers that explain the synthesis on its front page.

## If you only have an afternoon

1. [A Very Gentle Introduction](http://mrg.cs.ox.ac.uk/publications/a-very-gentle-introduction-to-multiparty-session-types/main.pdf),
   sections 1 and 2.
2. [Your first protocol](../getting-started/first-protocol.md) and [Choices and
   recursion](../getting-started/choices-and-recursion.md) on this site.
3. The Scribble language guide, the grammar chapter.
4. Skim [How projection works](../internals/projection.md) to see the rules as equations, and
   [How checks work](../internals/checks.md) to see what a checker actually rejects.
