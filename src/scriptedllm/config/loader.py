from __future__ import annotations

from pathlib import Path

import yaml

from scriptedllm.core.fsm import FSM
from scriptedllm.core.llm import create_provider, BaseLLMProvider
from scriptedllm.core.validator import OutputValidator
from scriptedllm.knowledge.base import KnowledgeBase
from scriptedllm.knowledge.loader import load_knowledge


def load_scenario(path: str | Path) -> dict:
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    return yaml.safe_load(text)


def build_from_scenario(
    scenario_path: str | Path,
) -> tuple[FSM, BaseLLMProvider, KnowledgeBase, OutputValidator, dict]:
    scenario_path = Path(scenario_path)
    scenario = load_scenario(scenario_path)

    fsm = FSM.from_dict(scenario)
    llm = create_provider(scenario.get("llm", {}))

    kb_path = scenario.get("knowledge_base")
    if kb_path:
        kb_full_path = scenario_path.parent / kb_path
        kb = load_knowledge(kb_full_path)
    else:
        kb = KnowledgeBase()

    validator = OutputValidator(constraints=scenario.get("constraints", []))

    return fsm, llm, kb, validator, scenario
