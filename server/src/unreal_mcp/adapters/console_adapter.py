"""UnrealConsoleAdapter — IConsoleLog backed by UnrealBridge."""
from __future__ import annotations

import uuid

from biome_editor.interfaces import IConsoleLog


class UnrealConsoleAdapter(IConsoleLog):
    """Adapts IConsoleLog contract to UE bridge commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def get_logs(self, count: int = 50, level: str = "all") -> list[dict]:
        """Return recent log entries."""
        result = await self._bridge.send("get_log", {"count": count})
        return [result]

    async def mark(self) -> str:
        """Return a mark ID; UE does not support server-side marks, return client UUID."""
        return str(uuid.uuid4())

    async def get_since(self, mark_id: str) -> list[dict]:
        """Return logs since the given mark (UE returns all recent logs)."""
        result = await self._bridge.send("get_log", {"count": 100})
        return [result]
