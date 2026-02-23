from __future__ import annotations

import json
from pathlib import Path

import yaml

from scriptedllm.knowledge.base import KnowledgeBase


def load_knowledge(path: str | Path) -> KnowledgeBase:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Knowledge file not found: {path}")

    text = path.read_text(encoding="utf-8")

    if path.suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text)
    elif path.suffix == ".json":
        data = json.loads(text)
    else:
        '''
        todo add .md and other file formats
        and maybe create a parser
        '''
        raise ValueError(f"Unsupported knowledge file format: {path.suffix}")

    return KnowledgeBase(data=data or {})
