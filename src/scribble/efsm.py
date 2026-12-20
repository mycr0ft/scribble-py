r"""Extended finite-state machines from local protocols.

A local protocol says what a role does; an EFSM says what it does *in which order*, as
a graph. The graph is what a runtime monitor interprets, what a code generator walks, and
what a systems engineer draws, so this module is the hinge between the language and
everything downstream.

Write \(\mathcal{E} = (S, s_0, \delta, F)\) for the machine built from a local protocol
\(L\) for role \(r\). States are program points of \(L\) (one per boundary between
interactions), \(s_0\) is the point before the first interaction, and \(F \subseteq S\) is
the set of points at which \(L\) has ended. Transitions carry one of three labels:

\[
\delta \subseteq S \times \bigl(\{\text{send}\} \times \text{Peer} \times M
\;\cup\; \{\text{recv}\} \times \text{Peer} \times M
\;\cup\; \{\tau\}\bigr) \times S
\tag{E1}
\]

where \(M\) is the set of messages. A `send` transition is enabled by the process itself,
a `recv` transition by the arrival of a message from the named peer, and \(\tau\) (tau) is
an internal move with no interaction. Tau transitions appear in exactly two places: leaving
a choice branch to join the rest of the protocol, and leaving a `rec` block.

The construction is a continuation-passing walk over the local protocol. For a block
processed from state \(s\):

\[
\mathrm{build}([\;], s) = s \qquad
\mathrm{build}(i :: \mathit{rest}, s) = \mathrm{build}(\mathit{rest}, \mathrm{step}(i, s))
\tag{E2}
\]

with \(\mathrm{step}\) the rules below, and `None` standing for "this path does not
continue", which is how a branch that ends in `continue` is represented.

* Message \(m\) to or from peer \(p\): a fresh state \(s'\) and one transition \(s
  \xrightarrow{\text{send}/\text{recv}(p,m)} s'\).
* Choice with branches \(B_1 \dots B_n\): build each branch from the same \(s\), giving exit
  states \(e_1 \dots e_n\); a fresh join state \(j\); one \(\tau\) transition \(e_i \to j\)
  for every \(e_i \ne \bot\); the block continues from \(j\). Because every branch of a
  well-formed choice begins with a message from the subject, the transitions out of \(s\)
  carry distinct labels and the machine stays deterministic.
* `rec X { B }`: the state at entry is the loop head \(h\), `continue X` inside \(B\) is a
  transition back to \(h\), and the body's ordinary exit \(e\) moves through a fresh state
  after the loop.

\[
\mathrm{step}(\text{continue } X, s) = \bot, \qquad
\delta \ni s \xrightarrow{\tau} h_X
\tag{E3}
\]

The machine is deterministic when no state has two outgoing transitions with the same
`recv` label, since a receiver that cannot tell two incoming messages apart cannot decide
which branch it is in. That condition is the EFSM statement of the choice rule the checker
already enforces at the level of the global protocol, and :meth:`Efsm.nondeterminism`
reports the states that violate it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from . import ast

TransitionKind = Literal["send", "recv", "tau", "call"]


@dataclass(frozen=True)
class EfsmState:
    """One program point of a local protocol."""

    name: str
    accepting: bool = False


@dataclass(frozen=True)
class EfsmTransition:
    """One labelled edge. ``label`` is the message operator, or ``""`` for tau and call."""

    source: str
    target: str
    kind: TransitionKind
    peer: str = ""
    label: str = ""


@dataclass(frozen=True)
class Efsm:
    """The machine for one role of one protocol."""

    protocol: str
    role: str
    initial: str
    states: tuple[EfsmState, ...]
    transitions: tuple[EfsmTransition, ...]

    def state(self, name: str) -> EfsmState:
        for candidate in self.states:
            if candidate.name == name:
                return candidate
        raise KeyError(name)

    def outgoing(self, name: str) -> tuple[EfsmTransition, ...]:
        return tuple(t for t in self.transitions if t.source == name)

    def accepting(self) -> tuple[str, ...]:
        return tuple(s.name for s in self.states if s.accepting)

    def reachable(self) -> frozenset[str]:
        seen = {self.initial}
        frontier = [self.initial]
        while frontier:
            here = frontier.pop()
            for transition in self.outgoing(here):
                if transition.target not in seen:
                    seen.add(transition.target)
                    frontier.append(transition.target)
        return frozenset(seen)

    def decisions(self) -> tuple[str, ...]:
        """States where this role chooses, i.e. two or more sends or calls are enabled."""
        chosen: list[str] = []
        for state in self.states:
            options = [t for t in self.outgoing(state.name) if t.kind in {"send", "call"}]
            if len(options) > 1:
                chosen.append(state.name)
        return tuple(chosen)

    def nondeterminism(self) -> tuple[str, ...]:
        """States with two receives of the same label, which no monitor can resolve."""
        bad: list[str] = []
        for state in self.states:
            labels = [(t.peer, t.label) for t in self.outgoing(state.name) if t.kind == "recv"]
            if len(labels) != len(set(labels)):
                bad.append(state.name)
        return tuple(bad)

    def to_dot(self) -> str:
        """DOT rendering, so a reviewer can look at the machine instead of the list."""
        lines = [
            f"digraph {self.protocol}__{self.role} {{",
            "  rankdir=LR;",
            '  node [shape=circle, fontname="monospace"];',
            f'  start [shape=point]; start -> "{self.initial}";',
        ]
        for state in self.states:
            shape = "doublecircle" if state.accepting else "circle"
            lines.append(f'  "{state.name}" [shape={shape}];')
        for transition in self.transitions:
            if transition.kind == "tau":
                label = "tau"
            elif transition.kind == "call":
                label = "call"
            else:
                arrow = "!" if transition.kind == "send" else "?"
                label = f"{arrow}{transition.label}@{transition.peer}"
            lines.append(f'  "{transition.source}" -> "{transition.target}" [label="{label}"];')
        lines.append("}")
        return "\n".join(lines)


class _Builder:
    def __init__(self, protocol: str, role: str) -> None:
        self.protocol = protocol
        self.role = role
        self.prefix = f"{protocol}__{role}"
        self.states: list[EfsmState] = []
        self.transitions: list[EfsmTransition] = []
        self.counter = 0
        self.loop_heads: dict[str, str] = {}

    def fresh(self, suffix: str | None = None) -> str:
        if suffix is not None:
            name = f"{self.prefix}_{suffix}"
            if any(s.name == name for s in self.states):
                return self.fresh()
        else:
            name = f"{self.prefix}_{self.counter}"
        self.counter += 1
        self.states.append(EfsmState(name))
        return name

    def add(
        self, source: str, target: str, kind: TransitionKind, peer: str = "", label: str = ""
    ) -> None:
        self.transitions.append(EfsmTransition(source, target, kind, peer, label))

    def mark_accepting(self, name: str) -> None:
        self.states = [EfsmState(s.name, s.name == name or s.accepting) for s in self.states]

    # --------------------------------------------------------------- construction

    def build_block(self, items: tuple[ast.LNode, ...], state: str | None) -> str | None:
        for item in items:
            if state is None:
                return None
            state = self.build_item(item, state)
        return state

    def build_item(self, item: ast.LNode, state: str) -> str | None:
        if isinstance(item, ast.LSend | ast.LRecv):
            target = self.fresh()
            kind: TransitionKind = "send" if isinstance(item, ast.LSend) else "recv"
            self.add(state, target, kind, item.peer, _label(item.message))
            return target
        if isinstance(item, ast.LChoice):
            exits = [self.build_block(branch.items, state) for branch in item.branches]
            join = self.fresh()
            for exit_state in exits:
                if exit_state is not None and exit_state != join:
                    self.add(exit_state, join, "tau")
            return join
        if isinstance(item, ast.LRecursion):
            head = self.fresh(suffix=item.var)
            self.loop_heads[item.var] = head
            # Enter the loop from the incoming state.
            self.add(state, head, "tau")
            body_exit = self.build_block(item.block.items, head)
            # The loop is left by a branch that does not continue, so the body's ordinary
            # exit is the exit of the loop; adding a state there would only add a tau.
            return body_exit if body_exit is not None else head
        if isinstance(item, ast.LContinue):
            loop_head = self.loop_heads.get(item.var)
            if loop_head is None:  # a validated module cannot reach here
                raise ValueError(f"continue of unknown loop {item.var}")
            self.add(state, loop_head, "tau")
            return None
        if isinstance(item, ast.LDo):
            target = self.fresh()
            self.add(state, target, "call", label=item.proto.last)
            return target
        raise TypeError(f"unhandled local node {type(item).__name__}")


def _label(message: ast.Message) -> str:
    return message.label()


def from_local(local: ast.LProtocolDecl) -> Efsm:
    """Build the machine for one projected local protocol."""
    builder = _Builder(local.protocol_name, local.role)
    start = builder.fresh()
    end = builder.build_block(local.block.items, start)
    if end is not None:
        builder.mark_accepting(end)
    return Efsm(
        protocol=local.protocol_name,
        role=local.role,
        initial=start,
        states=tuple(builder.states),
        transitions=tuple(builder.transitions),
    )


def from_module(module: ast.Module, protocol: str, role: str) -> Efsm:
    """Project then build, which is what a caller usually wants."""
    from . import projection

    return from_local(projection.project(module, protocol, role))
