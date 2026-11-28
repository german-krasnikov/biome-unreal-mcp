"""UnrealProjectSettingsAdapter — IProjectSettings backed by UnrealBridge."""
from __future__ import annotations

from typing import Any

from biome_editor.interfaces import IProjectSettings


class UnrealProjectSettingsAdapter(IProjectSettings):
    """Maps IProjectSettings to UE GConfig commands."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def get_setting(self, key: str, default: Any = None) -> Any:
        parts = key.rsplit("/", 1)
        section = parts[0] if len(parts) > 1 else ""
        setting_key = parts[-1]
        result = await self._bridge.send("get_project_setting", {
            "section": section,
            "key": setting_key,
        })
        if isinstance(result, dict) and "value" in result:
            return result["value"]
        return default

    async def set_setting(self, key: str, value: Any) -> dict:
        parts = key.rsplit("/", 1)
        section = parts[0] if len(parts) > 1 else ""
        setting_key = parts[-1]
        return await self._bridge.send("set_project_setting", {
            "section": section,
            "key": setting_key,
            "value": str(value),
        })
