"""UnrealSignalAdapter — ISignalSystem backed by UE delegates."""
from __future__ import annotations

from biome_editor.interfaces import ISignalSystem


class UnrealSignalAdapter(ISignalSystem):
    """Maps ISignalSystem to UE dynamic delegate commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def list_signals(self, node_path: str) -> list[dict]:
        return await self._bridge.send("list_delegates", {"label": node_path})

    async def connect_signal(
        self, source: str, signal: str, target: str, method: str
    ) -> dict:
        return await self._bridge.send("bind_delegate", {
            "label": source,
            "delegate_name": signal,
            "target_label": target,
            "function_name": method,
        })

    async def disconnect_signal(
        self, source: str, signal: str, target: str, method: str
    ) -> dict:
        return await self._bridge.send("unbind_delegate", {
            "label": source,
            "delegate_name": signal,
            "target_label": target,
        })

    async def get_connections(self, node_path: str, signal: str) -> list[dict]:
        return await self._bridge.send("get_delegate_bindings", {
            "label": node_path,
            "delegate_name": signal,
        })
