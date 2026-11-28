"""Actor CRUD tools — thin bridge wrappers."""
from __future__ import annotations


async def create_actor(bridge, class_name: str, label: str) -> dict:
    """Spawn a new actor of the given UE class."""
    return await bridge.send("create_actor", {"class_name": class_name, "label": label})


async def delete_actor(bridge, label: str) -> dict:
    """Destroy an actor by its label."""
    return await bridge.send("delete_actor", {"label": label})


async def get_actor(bridge, label: str) -> dict:
    """Get actor info (transform + components) by label."""
    return await bridge.send("get_actor", {"label": label})


async def set_actor_property(bridge, label: str, prop: str, value: str) -> dict:
    """Set a reflected property on an actor via FProperty."""
    return await bridge.send("set_actor_property", {"label": label, "prop": prop, "value": value})


async def rename_actor(bridge, label: str, new_label: str) -> dict:
    """Rename an actor via SetActorLabel."""
    return await bridge.send("rename_actor", {"label": label, "new_label": new_label})
