"""UnrealVerifyAdapter — IVerifySystem backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import IVerifySystem


class UnrealVerifyAdapter(IVerifySystem):

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def validate_references(self) -> dict:
        return await self._bridge.send("validate_references", {})

    async def scan_scene(self) -> dict:
        return await self._bridge.send("scan_scene", {})

    async def verify_after_change(self) -> dict:
        return await self._bridge.send("verify_after_change", {})
