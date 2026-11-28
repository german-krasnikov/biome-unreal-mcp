"""Project settings tools — thin bridge wrappers."""
from __future__ import annotations


async def get_project_setting(
    bridge, section: str, key: str, config_file: str = "Engine",
) -> dict:
    """Get a project setting from DefaultEngine.ini / DefaultGame.ini."""
    return await bridge.send("get_project_setting", {
        "section": section,
        "key": key,
        "config_file": config_file,
    })


async def set_project_setting(
    bridge, section: str, key: str, value: str, config_file: str = "Engine",
) -> dict:
    """Set a project setting value."""
    return await bridge.send("set_project_setting", {
        "section": section,
        "key": key,
        "value": value,
        "config_file": config_file,
    })


async def get_editor_pref(bridge, section: str, key: str) -> dict:
    """Get an editor preference value."""
    return await bridge.send("get_editor_pref", {"section": section, "key": key})
