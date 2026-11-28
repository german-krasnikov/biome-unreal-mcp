"""UnrealPlayModeAdapter — PIE control."""
from __future__ import annotations


class UnrealPlayModeAdapter:
    """Play-In-Editor control backed by UnrealBridge."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def start_play_mode(self, simulate: bool = False) -> dict:
        """Start PIE session."""
        return await self._bridge.send("start_pie", {"simulate": simulate})

    async def stop_play_mode(self) -> dict:
        """Stop PIE session."""
        return await self._bridge.send("stop_pie", {})

    async def is_playing(self) -> dict:
        """Get current PIE state."""
        return await self._bridge.send("is_playing", {})
