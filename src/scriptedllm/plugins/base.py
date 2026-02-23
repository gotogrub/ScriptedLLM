from __future__ import annotations

import abc


class BasePlugin(abc.ABC):
    name: str = "base"

    def __init__(self, engine):
        self.engine = engine

    async def on_start(self) -> None:
        pass

    async def on_stop(self) -> None:
        pass

    async def on_message(self, user_id: str, text: str, channel: str) -> str | None:
        return None

    async def on_state_change(self, user_id: str, old_state: str, new_state: str) -> None:
        pass
