"""UnrealViewportAdapter — IViewportCapture backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import IViewportCapture


class UnrealViewportAdapter(IViewportCapture):
    """Viewport capture and camera control backed by UnrealBridge."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def screenshot(self, camera: str = "scene") -> bytes:
        result = await self._bridge.send("screenshot", {})
        if isinstance(result, dict) and "png_base64" in result:
            import base64
            return base64.b64decode(result["png_base64"])
        return b""

    async def screenshot_game(self, camera: str | None = None) -> bytes:
        result = await self._bridge.send("screenshot_game", {})
        if isinstance(result, dict) and "png_base64" in result:
            import base64
            return base64.b64decode(result["png_base64"])
        return b""

    async def get_camera(self) -> dict:
        return await self._bridge.send("get_camera", {})

    async def set_camera(self, location: str = "", rotation: str = "") -> dict:
        return await self._bridge.send("set_camera", {"location": location, "rotation": rotation})
