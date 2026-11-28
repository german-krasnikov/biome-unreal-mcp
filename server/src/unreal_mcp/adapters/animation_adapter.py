"""UnrealAnimationAdapter — IAnimationSystem backed by UnrealBridge."""
from __future__ import annotations

from typing import Any

from biome_editor.interfaces.animation import IAnimationSystem


class UnrealAnimationAdapter(IAnimationSystem):
    """Adapts IAnimationSystem contract to UE bridge commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def list_animations(self, object_path: str) -> list[str]:
        result = await self._bridge.send("list_anims", {"label": object_path})
        return result

    async def get_animation(self, object_path: str, name: str) -> dict:
        """Fetch animation asset metadata by path.

        UE animation assets are global (not per-actor); `object_path` is
        accepted for ABC compatibility but not forwarded to the bridge.
        """
        return await self._bridge.send("get_anim", {"anim_path": name})

    async def play_animation(self, object_path: str, name: str, speed: float = 1.0) -> dict:
        return await self._bridge.send("play_anim", {
            "label": object_path, "anim_path": name, "loop": False, "speed": speed,
        })

    async def stop_animation(self, object_path: str) -> dict:
        return await self._bridge.send("stop_anim", {"label": object_path})

    async def set_animation_property(
        self, object_path: str, name: str, prop: str, value: Any
    ) -> dict:
        return await self._bridge.send("set_anim_property", {
            "label": object_path, "prop": prop, "value": str(value),
        })
