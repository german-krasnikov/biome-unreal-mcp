"""UnrealComponentAdapter — component operations wrapper (standalone, no ABC)."""
from __future__ import annotations


class UnrealComponentAdapter:
    """Convenience wrapper for component operations over UnrealBridge."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def add(self, label: str, component_type: str) -> dict:
        return await self._bridge.send("add_component", {"label": label, "component_type": component_type})

    async def remove(self, label: str, component_name: str) -> dict:
        return await self._bridge.send("remove_component", {"label": label, "component_name": component_name})

    async def get(self, label: str, component_name: str) -> dict:
        return await self._bridge.send("get_component", {"label": label, "component_name": component_name})

    async def list(self, label: str) -> dict:
        return await self._bridge.send("list_components", {"label": label})
