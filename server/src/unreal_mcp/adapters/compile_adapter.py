"""UnrealCompileAdapter — ICompileSystem backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import ICompileSystem


class UnrealCompileAdapter(ICompileSystem):
    """Maps ICompileSystem to UE compile commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge
        self._compiling = False

    async def get_errors(self) -> list[dict]:
        result = await self._bridge.send("get_compile_status", {})
        if isinstance(result, dict):
            return result.get("errors", [])
        return []

    @property
    def is_compiling(self) -> bool:
        return self._compiling

    async def sync(self, timeout: float = 60.0) -> None:
        self._compiling = True
        try:
            await self._bridge.send("sync_ue", {"timeout": timeout})
        finally:
            self._compiling = False
