"""Viewport tools — screenshot, camera get/set."""
from __future__ import annotations


async def screenshot(bridge) -> dict:
    """Capture the active editor viewport as base64 PNG."""
    return await bridge.send("screenshot", {})


async def get_camera(bridge) -> dict:
    """Get the editor viewport camera location, rotation, and FOV."""
    return await bridge.send("get_camera", {})


async def set_camera(bridge, location: str = "", rotation: str = "") -> dict:
    """Set the editor viewport camera location and rotation."""
    return await bridge.send("set_camera", {"location": location, "rotation": rotation})


async def screenshot_game(bridge) -> dict:
    """Capture the PIE game viewport as base64 PNG."""
    return await bridge.send("screenshot_game", {})
