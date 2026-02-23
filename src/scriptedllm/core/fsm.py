from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class TransitionResult(Enum):
    OK = "ok"
    FALLBACK = "fallback"
    NO_MATCH = "no_match"


@dataclass
class Transition:
    intent: str
    target: str


@dataclass
class State:
    name: str
    message: str | None = None
    message_template: str | None = None
    action: str | None = None
    allowed_facts: list[str] = field(default_factory=list)
    transitions: list[Transition] = field(default_factory=list)
    is_terminal: bool = False

    def get_target(self, intent: str) -> str | None:
        for t in self.transitions:
            if t.intent == intent:
                return t.target
        for t in self.transitions:
            if t.intent == "other":
                return t.target
        return None


class FSM:
    def __init__(self, states: dict[str, State], initial_state: str):
        self.states = states
        self.initial_state = initial_state

    def get_state(self, name: str) -> State:
        if name not in self.states:
            raise KeyError(f"State '{name}' not found. Available: {list(self.states.keys())}")
        return self.states[name]

    def transition(self, current_state: str, intent: str) -> tuple[str, TransitionResult]:
        state = self.get_state(current_state)
        target = state.get_target(intent)

        if target is None:
            fallback = state.get_target("other")
            if fallback:
                return fallback, TransitionResult.FALLBACK
            return current_state, TransitionResult.NO_MATCH

        return target, TransitionResult.OK

    @classmethod
    def from_dict(cls, data: dict) -> FSM:
        states = {}
        for name, state_data in data.get("states", {}).items():
            transitions = []
            for t in state_data.get("transitions", []):
                transitions.append(Transition(intent=t["intent"], target=t["target"]))

            states[name] = State(
                name=name,
                message=state_data.get("message"),
                message_template=state_data.get("message_template"),
                action=state_data.get("action"),
                allowed_facts=state_data.get("allowed_facts", []),
                transitions=transitions,
                is_terminal=state_data.get("is_terminal", False),
            )

        return cls(states=states, initial_state=data["initial_state"])
