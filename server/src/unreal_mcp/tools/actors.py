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


async def duplicate_actor(
    bridge, label: str, new_label: str = "", offset: str = "0,0,100",
) -> dict:
    """Duplicate an actor with an optional new label."""
    return await bridge.send("duplicate_actor", {
        "label": label,
        "new_label": new_label,
        "offset": offset,
    })


async def reparent_actor(bridge, label: str, parent_label: str) -> dict:
    """Attach an actor to a new parent actor."""
    return await bridge.send("reparent_actor", {
        "label": label,
        "parent_label": parent_label,
    })


async def describe_actor(bridge, label: str) -> dict:
    """Get detailed description: class, components, properties, bounds."""
    return await bridge.send("describe_actor", {"label": label})


async def set_actor_hidden(bridge, label: str, hidden: bool) -> dict:
    """Set actor visibility (Hidden in Game flag)."""
    return await bridge.send("set_actor_hidden", {"label": label, "hidden": hidden})


async def get_actor_properties(bridge, label: str, category: str = "") -> dict:
    """Get all UPROPERTY values on the named actor."""
    return await bridge.send("get_actor_properties", {
        "label": label,
        "category": category,
    })


async def inspect(bridge, labels: str, compress: bool = False) -> dict:
    """Inspect multiple actors at once — returns components and properties."""
    return await bridge.send("inspect", {"labels": labels, "compress": compress})
