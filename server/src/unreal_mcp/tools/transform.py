"""Transform tools — thin bridge wrappers."""
from __future__ import annotations


async def get_transform(bridge, label: str) -> dict:
    """Get full transform (location/rotation/scale) of an actor."""
    return await bridge.send("get_transform", {"label": label})


async def set_transform(
    bridge, label: str,
    location: list[float], rotation: list[float], scale: list[float],
) -> dict:
    """Set full transform on an actor (supports undo)."""
    return await bridge.send("set_transform", {
        "label": label,
        "location": location,
        "rotation": rotation,
        "scale": scale,
    })


async def set_position(bridge, label: str, x: float, y: float, z: float) -> dict:
    """Set actor world location."""
    return await bridge.send("set_position", {"label": label, "x": x, "y": y, "z": z})


async def set_rotation(bridge, label: str, pitch: float, yaw: float, roll: float) -> dict:
    """Set actor world rotation (degrees)."""
    return await bridge.send("set_rotation", {"label": label, "pitch": pitch, "yaw": yaw, "roll": roll})


async def set_scale(bridge, label: str, x: float, y: float, z: float) -> dict:
    """Set actor scale."""
    return await bridge.send("set_scale", {"label": label, "x": x, "y": y, "z": z})


async def get_spatial_context(bridge, label: str, radius: float = 1000.0) -> dict:
    """Get nearby actors and spatial relationships for an actor."""
    return await bridge.send("get_spatial_context", {"label": label, "radius": radius})
