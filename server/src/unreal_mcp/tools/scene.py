"""Scene/level tools — thin bridge wrappers."""
from __future__ import annotations


async def get_scene_tree(bridge, depth: int = 10) -> dict:
    """Get UE level actor hierarchy."""
    return await bridge.send("get_scene_tree", {"depth": depth})


async def load_level(bridge, path: str) -> dict:
    """Load a level by asset path."""
    return await bridge.send("load_level", {"path": path})


async def save_level(bridge) -> dict:
    """Save the current level."""
    return await bridge.send("save_level", {})


async def get_world_info(bridge) -> dict:
    """Get world name, actor count, loaded levels."""
    return await bridge.send("get_world_info", {})
