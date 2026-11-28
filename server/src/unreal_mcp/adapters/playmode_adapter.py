"""UnrealPlayModeAdapter — IPlayMode backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import IPlayMode


class UnrealPlayModeAdapter(IPlayMode):
    """Play-In-Editor control backed by UnrealBridge."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge
        self._playing = False

    async def enter(self) -> dict:
        result = await self._bridge.send("start_pie", {"simulate": False})
        self._playing = True
        return result

    async def exit(self) -> dict:
        result = await self._bridge.send("stop_pie", {})
        self._playing = False
        return result

    @property
    def is_playing(self) -> bool:
        return self._playing

    async def get_state(self) -> str:
        result = await self._bridge.send("is_playing", {})
        if isinstance(result, dict):
            state = result.get("data", result.get("state", "stopped"))
            self._playing = state != "stopped"
            return state
        return str(result)
