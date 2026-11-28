"""UnrealEditorOpsAdapter — IEditorOps backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import IEditorOps


class UnrealEditorOpsAdapter(IEditorOps):
    """Maps IEditorOps to UE editor commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def undo(self) -> dict:
        return await self._bridge.send("undo_last", {})

    async def get_selection(self) -> list[str]:
        result = await self._bridge.send("get_selection", {})
        if isinstance(result, list):
            return result
        return result.get("actors", []) if isinstance(result, dict) else []

    async def select_node(self, path: str) -> dict:
        return await self._bridge.send("select_actor", {"label": path})

    async def describe_class(self, class_name: str) -> dict:
        return await self._bridge.send("describe_class", {"class_name": class_name})
