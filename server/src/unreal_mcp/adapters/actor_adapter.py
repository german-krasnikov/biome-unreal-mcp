"""UnrealActorAdapter — actor CRUD wrapper (standalone, no ABC)."""
from __future__ import annotations


class UnrealActorAdapter:
    """Convenience wrapper for actor operations over UnrealBridge."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def create(self, class_name: str, label: str) -> dict:
        return await self._bridge.send("create_actor", {"class_name": class_name, "label": label})

    async def delete(self, label: str) -> dict:
        return await self._bridge.send("delete_actor", {"label": label})

    async def get(self, label: str) -> dict:
        return await self._bridge.send("get_actor", {"label": label})

    async def set_property(self, label: str, prop: str, value: str) -> dict:
        return await self._bridge.send("set_actor_property", {"label": label, "prop": prop, "value": value})

    async def rename(self, label: str, new_label: str) -> dict:
        return await self._bridge.send("rename_actor", {"label": label, "new_label": new_label})
