# Why another implementation

There are already two Python things called Scribble: the Java tool, which is alive, and a
Python port from 2014, which is not. This page explains what was wrong with the port, why
that turned into a rewrite rather than a fork, and what this project therefore promises and
does not promise.

## The short version

`scribble/scribble-python` carries **no licence file and no per-file licence headers in any
commit**. Copyright default is "all rights reserved", so the code is readable but not
reusable: no derivative work, no redistribution, no warranty, no permission to copy a
function into another project. The repository was last pushed 2014-05-27 and its last
recorded commit predates the modern Java tool by a decade of protocol-language work.

Forking it would have inherited the problem: a fork copies the code, and a copy of
unlicensed code is still unlicensed. What a fork could not do is give anyone permission it
never had.

## What was actually done

1. Read the language definition and the reference implementation.
   `scribble/scribble-java` is **Apache-2.0** (its `LICENSE.txt` reads "Copyright 2012
   Scribble authors", Apache License 2.0), so reading it, learning from it, and
   reimplementing its behaviour is exactly what the licence permits and what any language
   implementation does.
2. Write the Python side from scratch: a new Lark grammar, new dataclasses, new checks, new
   projection, new printer. No Java source is translated, no file is copied, and the tests
   and examples are new files written for this repository.
3. Record the relationship in [NOTICE](https://github.com/mycr0ft/scribble-py/blob/main/NOTICE)
   and the licence in [LICENSE](https://github.com/mycr0ft/scribble-py/blob/main/LICENSE)
   (MPL-2.0), so that the next person does not have to reconstruct this reasoning.

The word for this is *reimplementation*, not *fork*, and the distinction is legal rather
than rhetorical. It is also why this project can exist at all: a from-scratch
implementation can be licensed, tested, packaged, and maintained, and an unlicensed copy
cannot.

## Why a Python implementation, specifically

- The reference tool is a Java toolchain (Maven, ANTLR, generated sources). Scripting a
  protocol check into a test suite or a code-generation step should not require a JVM build.
- The other live implementations target other languages: Choral and Mungo for the JVM
  ecosystem, mpstk for Scala, an MPST library for Rust, monitored actors for Erlang. Python
  is where a lot of glue code and test harnesses live, and it had only the 2014 port.
- Python's dataclasses and a parser generator make the three stages (parse, check, project)
  small enough that a reader can audit the semantics: see [Pipeline and data
  model](../internals/pipeline.md) and [How projection works](../internals/projection.md).

## What this does not claim

- It is not a replacement for the Java tool today. The Java tool has EFSM, code generation,
  and a session runtime; this one has parser, checks, and projection
  ([Roadmap](../roadmap.md)).
- It is not bit-compatible with the 2014 port, and it does not try to be. Where the port and
  the Java implementation disagree, this follows the Java implementation.
- It is not a complete implementation of the language as the 2014 chapter defines it. The
  [deviations page](../design/deviations.md) lists every known difference, including the two
  that are tightening (identifiers, reserved words) and the two that are gaps (`wrap` and
  `disconnect` projection, recursive `do`).

## The maintenance commitment, stated plainly

An implementation that other people install has to keep working. That means: a test suite
that runs on every supported Python version, a documentation site that states what is and
is not implemented, a roadmap that says what is next, and a licence that permits use. All
four exist in this repository, and the [contributing page](../contributing.md) says how to keep
them true.
