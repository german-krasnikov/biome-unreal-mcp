"""Play-In-Editor tools — start/stop PIE, query state."""
from __future__ import annotations


async def start_pie(bridge, simulate: bool = False) -> dict:
    """Request Play In Editor (PIE) session."""
    return await bridge.send("start_pie", {"simulate": simulate})


async def stop_pie(bridge) -> dict:
    """Request end of the current PIE session."""
    return await bridge.send("stop_pie", {})


async def is_playing(bridge) -> dict:
    """Get current PIE state: 'stopped', 'playing', or 'simulating'."""
    return await bridge.send("is_playing", {})


async def get_play_state(bridge) -> dict:
    """Get detailed PIE state: mode, world context, elapsed time."""
    return await bridge.send("get_play_state", {})
