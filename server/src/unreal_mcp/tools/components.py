"""Component tools — thin bridge wrappers."""
from __future__ import annotations


async def add_component(bridge, label: str, component_type: str) -> dict:
    """Add a component of the given UE type to an actor."""
    return await bridge.send("add_component", {"label": label, "component_type": component_type})


async def remove_component(bridge, label: str, component_name: str) -> dict:
    """Remove a named component from an actor."""
    return await bridge.send("remove_component", {"label": label, "component_name": component_name})


async def get_component(bridge, label: str, component_name: str) -> dict:
    """Get a component's properties by name."""
    return await bridge.send("get_component", {"label": label, "component_name": component_name})


async def list_components(bridge, label: str) -> dict:
    """List all components attached to an actor."""
    return await bridge.send("list_components", {"label": label})


async def set_component_property(
    bridge, label: str, comp_name: str, prop: str, value: str,
) -> dict:
    """Set a UPROPERTY on a component by name."""
    return await bridge.send("set_component_property", {
        "label": label,
        "comp_name": comp_name,
        "prop": prop,
        "value": value,
    })
