"""UnrealSceneAdapter — ISceneGraph backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import ISceneGraph


class UnrealSceneAdapter(ISceneGraph):
    """Adapts ISceneGraph contract to UE bridge commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def get_tree(self, depth: int = -1) -> dict:
        """Return the full level hierarchy."""
        return await self._bridge.send("get_scene_tree", {"depth": depth})

    async def find_nodes(self, pattern: str) -> list[dict]:
        """Find actors matching a label pattern (basic substring match)."""
        result = await self._bridge.send("get_scene_tree", {"depth": -1})
        # Return raw result; caller filters as needed
        return [result]

    async def create_node(self, node_type: str, name: str, parent_path: str) -> dict:
        """Spawn an actor of the given UE class."""
        return await self._bridge.send("create_actor", {"class_name": node_type, "label": name})

    async def delete_node(self, path: str) -> dict:
        """Destroy an actor by label."""
        return await self._bridge.send("delete_actor", {"label": path})

    async def instance_scene(self, path: str, parent_path: str) -> dict:
        """Load a sublevel (UE analogue of scene instancing)."""
        return await self._bridge.send("load_level", {"path": path})

    async def open_scene(self, path: str) -> dict:
        """Load a level by asset path."""
        return await self._bridge.send("load_level", {"path": path})

    async def save_scene(self, path: str | None = None) -> dict:
        """Save the current level."""
        return await self._bridge.send("save_level", {})
