"""UnrealTransformAdapter — ITransformSystem backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import ITransformSystem


class UnrealTransformAdapter(ITransformSystem):
    """Adapts ITransformSystem contract to UE bridge commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    # --- ITransformSystem abstract methods ---

    async def set_transform(
        self,
        path: str,
        position: list[float] | None = None,
        rotation: list[float] | None = None,
        scale: list[float] | None = None,
    ) -> dict:
        """Set transform; pass only the components you want to change."""
        args: dict = {"label": path}
        if position is not None:
            args["location"] = position
        if rotation is not None:
            args["rotation"] = rotation
        if scale is not None:
            args["scale"] = scale
        return await self._bridge.send("set_transform", args)

    async def get_spatial_context(self, path: str) -> dict:
        """Return full transform for the given actor path."""
        return await self._bridge.send("get_transform", {"label": path})

    # --- UE-specific convenience method ---

    async def get_transform(self, label: str) -> dict:
        """Get full transform of an actor by label."""
        return await self._bridge.send("get_transform", {"label": label})
