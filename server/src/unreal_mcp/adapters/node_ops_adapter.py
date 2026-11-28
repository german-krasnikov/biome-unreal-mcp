"""UnrealNodeOpsAdapter — INodeOps backed by UnrealBridge."""
from __future__ import annotations

from typing import Any

from biome_editor.interfaces import INodeOps


class UnrealNodeOpsAdapter(INodeOps):
    """Maps INodeOps to UE actor mutation commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def rename(self, path: str, new_name: str) -> dict:
        return await self._bridge.send("rename_actor", {
            "label": path,
            "new_label": new_name,
        })

    async def reparent(self, path: str, new_parent: str) -> dict:
        return await self._bridge.send("reparent_actor", {
            "label": path,
            "parent_label": new_parent,
        })

    async def duplicate(self, path: str, new_name: str | None = None) -> dict:
        args: dict = {"label": path}
        if new_name:
            args["new_label"] = new_name
        return await self._bridge.send("duplicate_actor", args)

    async def describe(self, path: str) -> dict:
        return await self._bridge.send("describe_actor", {"label": path})

    async def call_method(
        self, path: str, method: str, args: list[Any] | None = None
    ) -> dict:
        raise NotImplementedError("UE call_method not yet supported via TCP bridge")
