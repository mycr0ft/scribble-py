# Roadmap

Ordered by what unblocks the most downstream work.

## 1. Local protocol to EFSM

The intermediate form everything else consumes: states, transitions labelled with
(send, message) or (receive, message), accepting states, and the recursion variables
resolved into back edges.

- [x] state numbering with stable, human-readable names (`P__Buyer_1`, loop heads named
  after the `rec` variable)
- [x] accepting-state detection, including loops that only exit through a choice
- [x] `to_dot` for review, `decisions()` and `nondeterminism()` on the machine
- [ ] transition labels carrying payload types for code generation
- [ ] `do` calls instantiated rather than kept as one opaque edge
- [ ] state-count summary asserted in the test suite for every example role

## 2. Session runtime

The part that makes projected protocols executable rather than documentation.

- [ ] endpoint API: `Endpoint(local_protocol, transport)` with typed `send`/`recv`
- [ ] transport adaptation for in-memory channels, `asyncio` streams, ZeroMQ, and HTTP
- [ ] runtime monitors: reject a send the local protocol does not allow, and a receive
      that does not match the expected label
- [ ] a `Monitor` that validates an event trace against a global protocol, so a test suite
      can assert on a completed conversation

## 3. Code generation

- [ ] Python per-role skeletons from the EFSM (send/recv stubs with payload types)
- [ ] payload type mapping: `data <schema> ... as Alias` to a Python type annotation
- [ ] generated module layout that keeps projection output reviewable in a diff

## 4. Language coverage gaps

- [ ] `wrap` and `disconnect` projection, which needs a connection graph in the
      projection state
- [ ] recursive `do` (subprotocol cycles), currently rejected
- [ ] `interruptible` blocks
- [ ] `local` protocol declarations parsed from source, not only generated
- [ ] multi-module imports with name qualification
- [ ] `aux`/`explicit` modifiers carried into verification (currently parsed and ignored)

## 5. Verification beyond projection

- [ ] session subtyping for role substitution
- [ ] deadlock-freedom check on the global protocol as written, independent of projection
- [ ] conformance testing: an endpoint implementation checked against its local EFSM

## 6. Packaging and distribution

- [ ] PyPI trusted publishing
- [ ] `scribblec` binary wheel smoke test in CI
- [ ] docs site with the language reference and the projection rules stated precisely
