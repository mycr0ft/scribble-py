# People and tools around Scribble

Scribble did not appear from nowhere and it is not maintained by one person. This page maps
the research groups, the implementations, and where protocol files actually live, with a
link for each claim and a date where the date matters. It is a starting map, not a
complete bibliography; [the reading list](reading-list.md) is the ordered version.

## The language and its home

Scribble is a *protocol description language* for multiparty session types: you write one
global protocol and the tool derives a local protocol per role. The language, the theory
behind it, and the reference implementation come out of the Mobility Reading Group, now at
Oxford:

- [Mobility Reading Group](https://mrg.cs.ox.ac.uk/) at the Department of Computer Science,
  University of Oxford.
- [Nobuko Yoshida](https://www.cs.ox.ac.uk/people/nobuko.yoshida/), whose page collects the
  papers and talks that define the language.
- [The Scribble Protocol Language](https://doi.org/10.1007/978-3-319-05119-2_3), the 2014
  LNCS chapter that states the language as the group defined it.
- [A Very Gentle Introduction to Multiparty
  Session Types](http://mrg.cs.ox.ac.uk/publications/a-very-gentle-introduction-to-multiparty-session-types/main.pdf),
  the tutorial to read if the theory pages feel steep.

The language's own guide lives in a repository rather than a book:

- [scribble/scribble-language-guide](https://github.com/scribble/scribble-language-guide),
  Apache-2.0, last pushed 2016-10-16. This is the canonical syntax description, and the
  grammar in this project was written to agree with it.

## The reference implementation

- [scribble/scribble-java](https://github.com/scribble/scribble-java), Apache-2.0, last
  pushed 2024-10-03, five open issues. Core components: parser, AST, projection, EFSM,
  code generation, session runtime. This is the definition of "what Scribble does" that this
  Python implementation follows, and the [NOTICE](https://github.com/mycr0ft/scribble-py/blob/main/NOTICE)
  records that relationship.
- [scribble/scribble-python](https://github.com/scribble/scribble-python), no licence file
  and no per-file headers in any commit, last pushed 2014-05-27. A partial port; nothing in
  this repository is derived from it. See [Why another
  implementation](history.md) for the reasoning.

## Implementations that consume or extend Scribble

These are separate projects, each with its own semantics and its own place in the
literature. They are listed because a reader who wants to *use* session types in a
particular language should start from the one for that language.

| Project | Language | What it does | Link |
| --- | --- | --- | --- |
| Choral | Java | Object-oriented choreographic programming: write the choreography once, compile to each role | [choral-lang/choral](https://github.com/choral-lang/choral) |
| Mungo | Scala | Typestate checking for session-typed Scala; its examples include Scribble protocols | [Mungo at Glasgow](https://www.dcs.gla.ac.uk/research/mungo/) |
| mpstk | Scala/Java | Specify multiparty protocols and verify properties such as deadlock-freedom and liveness | [alcestes/mpstk](https://github.com/alcestes/mpstk) |
| MPST in Rust | Rust | Deadlock-free multiparty session-typed communication | [NicolasLagaillardie/mpst_rust_github](https://github.com/NicolasLagaillardie/mpst_rust_github) |
| Supervised Session Actors | Erlang | Session actors with supervision; the repository carries Scribble protocol files | [SimonJF/monitored-session-erlang](https://github.com/SimonJF/monitored-session-erlang) |
| STMonitor | Scala | Synthesises a type-checked Scala runtime monitor from a session type | [STMonitor](https://chrisbartoloburlo.github.io/stmonitor/index.html) |

The Scala side of this list overlaps: Mungo reads Scribble protocols to generate its
typestate definitions, which is why the [Scala-Mungo](https://github.com/Phoenixravier/Scala-Mungo)
repository contains an `SMTP_Scribble.scr`. That is one concrete answer to "does anyone use
`.scr` files in anger": yes, as the input format for generated code in other languages.

## Where protocol files actually live

GitHub code search for `global protocol` in `.scr` files returns the Java tool itself, the
ABCD use-case archive, the Rust implementation, and the Erlang one. The most useful of those
for a newcomer is:

- [epsrc-abcd/session-types-use-cases](https://github.com/epsrc-abcd/session-types-use-cases),
  the ABCD project's shared archive of session-type use cases. Note what it is: 15 stars, no
  licence file, last pushed 2016-02-29. It is a research artefact rather than a maintained
  library, and the absence of a licence means the text is readable but not reusable. Read it
  for the examples, write your own protocols, and do not copy the files into a product.

That repository is also the honest answer to a fair question: **the ecosystem is academic
and largely dormant.** The language guide has not changed since 2016, the Java tool since
2024, and the Python port since 2014. Scribble is used, cited, and taught, but the tooling
around it moves at the pace of theses and grants, not the pace of a library with a release
train. Whoever puts an implementation in front of working programmers inherits a
maintenance obligation that the original authors never signed up for, which is worth knowing
before adopting one.

## Why the mapping matters for this repository

Two consequences follow from the map above, and both are design constraints here:

1. **Syntax compatibility is not negotiable.** If this parser disagrees with the guide and
   the Java tool about what a file means, then `.scr` files already in the ABCD archive or
   in a Mungo checkout stop being portable. The [deviations
   page](../design/deviations.md) lists the two places where this implementation knowingly
   differs, and both are tightening rather than loosening.
2. **A Python implementation has to earn its place.** It is not enough to be a second
   parser. The plan is to reach the pieces the Java tool has and the Python one never did:
   EFSM, monitors, code generation ([Roadmap](../roadmap.md)). Until then, this project is
   honest about being a parser, a checker, and a projector.

## Citing this work

If you use it in a paper, cite the project repository and the language paper your reader
will want anyway:

```bibtex
@misc{scribblepy,
  author = {Fox, Jon R.},
  title  = {scribble-py: the Scribble protocol language in Python},
  year   = {2026},
  url    = {https://github.com/mycr0ft/scribble-py}
}
```

For the language itself, cite the 2014 LNCS chapter above rather than this implementation;
for the theory, see [the reading list](reading-list.md).
