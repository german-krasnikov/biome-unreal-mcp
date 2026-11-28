"""UnrealTimelineAdapter — ITimelineSystem backed by UnrealBridge."""
from __future__ import annotations

from typing import Any

from biome_editor.interfaces.timeline import ITimelineSystem


class UnrealTimelineAdapter(ITimelineSystem):
    """Adapts ITimelineSystem contract to UE bridge commands (LevelSequence)."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def list_tracks(self, object_path: str) -> dict:
        """Return sequence info dict. UE returns a summary dict, not a list."""
        result = await self._bridge.send("get_sequence", {"path": object_path})
        return result

    async def add_track(self, object_path: str, track_type: str, target: str) -> dict:
        return await self._bridge.send("add_track", {
            "path": object_path, "track_type": track_type, "target": target,
        })

    async def set_keyframe(
        self, object_path: str, track: int, time: float, value: Any
    ) -> dict:
        """UE LevelSequence uses integer track indices, not string names."""
        return await self._bridge.send("set_key", {
            "path": object_path, "track": track, "time": time, "value": str(value),
        })

    async def get_keyframes(self, object_path: str, track: int) -> list[dict]:
        """UE LevelSequence uses integer track indices, not string names."""
        result = await self._bridge.send("get_keys", {"path": object_path, "track": track})
        return result

    async def remove_track(self, object_path: str, track: str) -> dict:
        # Phase 3 scope: not in DSL catalog; return not-implemented
        return {"ok": False, "err": "remove_track not implemented in Phase 3"}

    async def play_timeline(self, object_path: str, from_time: float = 0.0) -> dict:
        return await self._bridge.send("play_sequence", {
            "path": object_path, "from_time": from_time,
        })

    async def stop_timeline(self, object_path: str) -> dict:
        return await self._bridge.send("stop_sequence", {"path": object_path})
