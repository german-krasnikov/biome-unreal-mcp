"""Editor operation tools — thin bridge wrappers."""
from __future__ import annotations


async def undo_last(bridge) -> dict:
    """Undo the last editor transaction."""
    return await bridge.send("undo_last", {})


async def get_selection(bridge) -> dict:
    """Get the currently selected actors in the editor."""
    return await bridge.send("get_selection", {})


async def select_actor(bridge, label: str, add: bool = False) -> dict:
    """Select an actor in the editor viewport."""
    return await bridge.send("select_actor", {"label": label, "add": add})


async def describe_class(bridge, class_name: str) -> dict:
    """Describe a UClass: properties, functions, parent class hierarchy."""
    return await bridge.send("describe_class", {"class_name": class_name})


async def get_project_path(bridge) -> dict:
    """Get the project root directory path."""
    return await bridge.send("get_project_path", {})


async def get_editor_mode(bridge) -> dict:
    """Get current editor mode (e.g. Default, Landscape, Foliage)."""
    return await bridge.send("get_editor_mode", {})


async def get_project_stats(bridge) -> dict:
    """Get project statistics: asset counts, map count, code modules."""
    return await bridge.send("get_project_stats", {})
