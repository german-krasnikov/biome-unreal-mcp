"""Console/log tools — thin bridge wrappers."""
from __future__ import annotations


async def get_log(bridge, count: int = 50) -> dict:
    """Get recent UE output log entries."""
    return await bridge.send("get_log", {"count": count})


async def execute_console_cmd(bridge, cmd: str) -> dict:
    """Execute a UE console command via GEngine->Exec."""
    return await bridge.send("execute_console_cmd", {"cmd": cmd})


async def console_mark(bridge) -> dict:
    """Set a log marker and return a mark_id for get_console_since."""
    return await bridge.send("console_mark", {})


async def get_console_since(bridge, mark_id: str) -> dict:
    """Get log entries since a mark_id from console_mark."""
    return await bridge.send("get_console_since", {"mark_id": mark_id})


async def console_clear(bridge) -> dict:
    """Clear the plugin log capture buffer."""
    return await bridge.send("console_clear", {})
