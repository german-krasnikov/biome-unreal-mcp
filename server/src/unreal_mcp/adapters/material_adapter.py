"""UnrealMaterialAdapter — IMaterialSystem backed by UnrealBridge."""
from __future__ import annotations

from typing import Any

from biome_editor.interfaces.materials import IMaterialSystem, MaterialPropertyInfo


class UnrealMaterialAdapter(IMaterialSystem):
    """Adapts IMaterialSystem contract to UE bridge commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def create_material(self, path: str, shader: str | None = None) -> dict:
        return await self._bridge.send("create_material", {
            "path": path, "parent": shader or "",
        })

    async def get_material(
        self, path: str | None = None, object_path: str | None = None, slot: int = 0
    ) -> dict:
        return await self._bridge.send("get_material", {"path": path or object_path or ""})

    async def set_material_property(self, path: str, prop: str, value: Any) -> dict:
        return await self._bridge.send("set_material_param", {
            "path": path, "param": prop, "value": str(value),
        })

    async def assign_material(
        self, object_path: str, material_path: str, slot: int = 0
    ) -> dict:
        return await self._bridge.send("assign_material", {
            "label": object_path, "material": material_path, "slot": slot,
        })

    async def list_material_properties(self, path: str) -> list[MaterialPropertyInfo]:
        result = await self._bridge.send("list_material_params", {"path": path})
        return result
