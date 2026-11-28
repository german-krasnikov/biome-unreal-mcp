"""UnrealPropertyAdapter — IPropertySystem backed by UnrealBridge."""
from __future__ import annotations

from typing import Any

from biome_editor.interfaces import IPropertySystem


class UnrealPropertyAdapter(IPropertySystem):
    """Maps IPropertySystem to UE actor property commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def get_properties(self, node_path: str) -> dict:
        return await self._bridge.send("get_actor_properties", {"label": node_path})

    async def set_property(self, node_path: str, prop: str, value: Any) -> dict:
        return await self._bridge.send("set_actor_property", {
            "label": node_path,
            "prop": prop,
            "value": str(value),
        })
