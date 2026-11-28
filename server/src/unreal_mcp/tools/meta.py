"""Meta/session tools — thin bridge wrappers."""
from __future__ import annotations


async def set_effort(bridge, level: int) -> dict:
    """Set the tool filtering effort level (1-5) for this session."""
    return await bridge.send("set_effort", {"level": level})


async def get_effort(bridge) -> dict:
    """Get the current effort level for this session."""
    return await bridge.send("get_effort", {})
