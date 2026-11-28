"""UnrealViewportAdapter — viewport capture and camera control."""
from __future__ import annotations


class UnrealViewportAdapter:
    """Viewport capture and camera control backed by UnrealBridge."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def screenshot(self) -> dict:
        """Capture the active editor viewport as base64 PNG."""
        return await self._bridge.send("screenshot", {})

    async def get_camera(self) -> dict:
        """Get the editor viewport camera location, rotation, and FOV."""
        return await self._bridge.send("get_camera", {})

    async def set_camera(self, location: str = "", rotation: str = "") -> dict:
        """Set the editor viewport camera location and rotation."""
        return await self._bridge.send("set_camera", {"location": location, "rotation": rotation})
