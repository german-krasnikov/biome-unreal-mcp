"""UnrealFilesystemAdapter — IFilesystem backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import IFilesystem


class UnrealFilesystemAdapter(IFilesystem):
    """Maps IFilesystem to UE file commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def read_file(self, path: str) -> str:
        result = await self._bridge.send("read_file", {"path": path})
        return result.get("content", "") if isinstance(result, dict) else str(result)

    async def write_file(self, path: str, content: str) -> dict:
        return await self._bridge.send("write_file", {"path": path, "content": content})

    async def list_dir(self, path: str) -> list[dict]:
        return await self._bridge.send("list_dir", {"path": path})

    async def search_files(
        self, pattern: str, in_path: str | None = None
    ) -> list[str]:
        args: dict = {"pattern": pattern}
        if in_path:
            args["path"] = in_path
        result = await self._bridge.send("search_files", args)
        if isinstance(result, list):
            return result
        return result.get("files", []) if isinstance(result, dict) else []
