"""UnrealBatchAdapter — IBatchSystem backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import IBatchSystem


class UnrealBatchAdapter(IBatchSystem):

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def execute_batch(self, commands: list[dict]) -> dict:
        import json
        return await self._bridge.send("batch", {"commands": json.dumps(commands)})
