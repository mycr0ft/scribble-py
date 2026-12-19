# Grammar, line by line

The whole grammar is one file, [`src/scribble/_grammar.lark`](https://github.com/mycr0ft/scribble-py/blob/main/src/scribble/_grammar.lark),
written for [Lark](https://github.com/lark-parser/lark) in LALR mode. This page walks it in
order and explains the decisions, because two of them are not obvious and both were forced
by real failures.

## Why keywords are literals, not tokens

The first version of this grammar declared each keyword as a prioritised terminal:

```text
_KW_DO.3: "do"
NAME: /[A-Za-z_][A-Za-z0-9_]*/
```

That looks right and is wrong. Lark's lexer orders terminals by priority before length, so
when the parser was ready for a message, the string `done` was chopped into the keyword `do`
plus the identifier `ne`. A protocol containing `done()` failed with a message pointing at
the wrong token entirely:

```text
Unexpected token Token('RPAR', ')') at line 15, column 10.
Expected one of: NAME
```

The grammar therefore writes keywords as string literals inside rules:

```text
msg_transfer: message "from" NAME "to" NAME ("," NAME)* ";"
```

Lark's longest-match rule then applies, so `done` lexes as one identifier and `do` lexes as
the keyword. Reserved words are enforced afterwards, on identifiers, which also gives a
better message than a lexer failure ever could: see `_check_reserved` in
[`parser.py`](https://github.com/mycr0ft/scribble-py/blob/main/src/scribble/parser.py).

## Modules, imports, declarations

```text
start: module

module: "module" qname ";" import_decl* nonproto_decl* proto_decl*
```

One file is one module. Non-protocol declarations must come before protocols, which is how
the reference implementation organises the language and keeps name resolution one pass.

```text
import_decl: "import" qname ("as" NAME)? ";"

nonproto_decl: data_decl | sig_decl

data_decl: ("data" | "type") "<" NAME ">" STRING "from" STRING "as" NAME ";"
sig_decl: "sig" "<" NAME ">" STRING "from" STRING "as" NAME ";"
```

`data` and `type` are synonyms; the reference implementation has both and deprecates one, so
both are accepted here. The angle-bracketed schema and the two strings are carried into the
AST untouched.

## Protocol headers

```text
proto_decl: proto_mods? "global" "protocol" NAME param_decls role_decls gblock ";"?

proto_mods: "aux" "explicit" -> mods_aux_explicit
          | "aux"            -> mods_aux
          | "explicit"       -> mods_explicit

param_decls: ("<" (param ("," param)*)? ">")?
param: ("data" | "type") NAME -> dataparam
     | "sig" NAME -> sigparam

role_decls: "(" role_decl ("," role_decl)* ")"
role_decl: "role" NAME
```

The three `proto_mods` alternatives produce different rule names so the transformer can tell
`aux`, `explicit`, and `aux explicit` apart even though the keywords themselves are filtered
out of the tree. The trailing `";"` after a protocol body is optional because both spellings
occur in the wild.

Parameters are optional, and an empty parameter list (`<>`) parses to no parameters, which
makes a generated header uniform with a hand-written one.

## Blocks and interactions

```text
gblock: "{" ginteraction* "}"

ginteraction: msg_transfer | connect | disconnect | wrap | choice | recursion | continue_ | do_
```

All eight interaction forms start with different tokens, so LALR decides between them
without lookahead gymnastics. `continue_` has a trailing underscore because `continue` is a
Python keyword and Lark rule names become method names.

```text
msg_transfer: message "from" NAME "to" NAME ("," NAME)* ";"

message: sig_lit | NAME

sig_lit: NAME "(" payelems? ")" | "(" payelems? ")"

payelems: payelem ("," payelem)*
payelem: qname ("@" NAME)?
```

Two things carry the semantics here. A **message** is either a signature literal or a bare
name; which of the two a bare name is (`sig` alias or signature parameter) is decided by name
resolution, because syntax cannot tell them apart. A **payload element** is a qualified name
with an optional `@Role`; the transformer classifies it as `delegation`, `qualified`, or
`simple`, and only `simple` names are resolved against declared types and parameters.

```text
choice: "choice" "at" NAME gblock ("or" gblock)*
recursion: "rec" NAME gblock
continue_: "continue" NAME ";"
```

`("or" gblock)*` rather than `+` is deliberate: a one-branch choice is a well-formedness
error with a useful message, not a parse error with a column number.

```text
do_: "do" qname nonrole_args role_args ";"
nonrole_args: ("<" (arg ("," arg)*)? ">")?
arg: sig_lit | qname
role_args: "(" NAME ("," NAME)* ")"
```

The angle-bracket arguments are optional and the parenthesised role arguments are not, which
matches how a call reads: `do Login(Server, IdP)`.

```text
connect: message "connect" NAME "to" NAME ";" | "connect" NAME "to" NAME ";"
disconnect: "disconnect" NAME "and" NAME ";"
wrap: "wrap" NAME "to" NAME ";"
```

The two `connect` alternatives differ in whether a message is being sent on the connection
being made; the second is sugar for an empty signature, and the transformer builds that empty
signature explicitly.

## Names and terminals

```text
qname: NAME ("." NAME)*
NAME: /[A-Za-z_][A-Za-z0-9_]*/
STRING: /"([^"\\]|\\.)*"/
```

`NAME` requires a letter or underscore first. The reference implementation's `ID` token also
accepts names that begin with a digit, which cannot survive a round trip through a code
generator, so this is a deliberate tightening rather than an oversight
([Deviations](../design/deviations.md)).

## Checking the grammar itself

The grammar is exercised by round-trip tests: every example is parsed, rendered by the
pretty-printer, parsed again, and compared. That catches the failure mode a hand-written
grammar is most prone to, which is accepting a construct the printer then renders differently.
