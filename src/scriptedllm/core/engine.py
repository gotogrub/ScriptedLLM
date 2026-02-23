from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from scriptedllm.core.fsm import FSM, TransitionResult
from scriptedllm.core.llm import BaseLLMProvider
from scriptedllm.core.validator import OutputValidator
from scriptedllm.knowledge.base import KnowledgeBase


@dataclass
class EngineResponse:
    text: str
    state: str
    intent: str | None = None
    validated: bool = True
    violations: list[str] = field(default_factory=list)


@dataclass
class UserSession:
    user_id: str
    current_state: str
    history: list[dict] = field(default_factory=list)
    data: dict = field(default_factory=dict)


class ScriptedEngine:
    def __init__(
        self,
        fsm: FSM,
        llm: BaseLLMProvider,
        knowledge_base: KnowledgeBase,
        validator: OutputValidator,
        config: dict | None = None,
    ):
        self.fsm = fsm
        self.llm = llm
        self.kb = knowledge_base
        self.validator = validator
        self.config = config or {}
        self._sessions: dict[str, UserSession] = {}
        self._fallback_message = self.config.get(
            "fallback_message",
            "I'm sorry, I can only help with topics within my scope. Can I assist you with something else?",
        )

    @classmethod
    def from_yaml(cls, path: str | Path) -> ScriptedEngine:
        from scriptedllm.config.loader import build_from_scenario

        fsm, llm, kb, validator, config = build_from_scenario(path)
        return cls(fsm=fsm, llm=llm, knowledge_base=kb, validator=validator, config=config)

    def get_session(self, user_id: str) -> UserSession:
        if user_id not in self._sessions:
            self._sessions[user_id] = UserSession(
                user_id=user_id,
                current_state=self.fsm.initial_state,
            )
        return self._sessions[user_id]

    def reset_session(self, user_id: str) -> None:
        self._sessions.pop(user_id, None)

    async def process(self, user_id: str, text: str) -> EngineResponse:
        session = self.get_session(user_id)
        state = self.fsm.get_state(session.current_state)

        available_intents = [t.intent for t in state.transitions]
        intent = await self.llm.classify_intent(text, available_intents)

        new_state_name, result = self.fsm.transition(session.current_state, intent)
        new_state = self.fsm.get_state(new_state_name)

        if result == TransitionResult.FALLBACK or result == TransitionResult.NO_MATCH:
            fallback_msg = new_state.message or self._fallback_message
            old_state = session.current_state
            session.current_state = new_state_name
            session.history.append({"user": text, "bot": fallback_msg, "state": old_state})
            return EngineResponse(
                text=fallback_msg,
                state=new_state_name,
                intent=intent,
            )

        if new_state.message and not new_state.action:
            response_text = self._render_template(new_state.message)
        else:
            response_text = await self._generate_response(text, new_state, session)

        validation = self.validator.validate(
            response_text,
            self.kb.data,
            new_state_name,
            new_state.allowed_facts,
        )

        if not validation.valid:
            response_text = new_state.message or self._fallback_message
            old_state = session.current_state
            session.current_state = new_state_name
            session.history.append({"user": text, "bot": response_text, "state": old_state})
            return EngineResponse(
                text=response_text,
                state=new_state_name,
                intent=intent,
                validated=False,
                violations=validation.violations,
            )

        old_state = session.current_state
        session.current_state = new_state_name
        session.history.append({"user": text, "bot": response_text, "state": old_state})

        return EngineResponse(
            text=response_text,
            state=new_state_name,
            intent=intent,
        )

    async def _generate_response(self, user_text: str, state, session: UserSession) -> str:
        facts = self.kb.get_all_facts_text(state.allowed_facts or None)

        system_prompt = (
            "You are a helpful assistant that ONLY uses the facts provided below. "
            "NEVER make up information. If you don't know something, say so.\n\n"
            f"Available facts:\n{facts}\n\n"
            f"Current conversation state: {state.name}"
        )

        if state.message_template:
            system_prompt += f"\nResponse template: {state.message_template}"

        constraints = self.config.get("constraints", [])
        if constraints:
            system_prompt += "\n\nConstraints:\n" + "\n".join(f"- {c}" for c in constraints)

        response = await self.llm.generate(prompt=user_text, system=system_prompt)
        return response.text

    def _render_template(self, template: str) -> str:
        variables = self.config.get("variables", {})
        try:
            return template.format(**variables)
        except KeyError:
            return template
