"""Console/log tools — thin bridge wrappers."""
from __future__ import annotations


async def get_log(bridge, count: int = 50) -> dict:
    """Get recent UE output log entries."""
    return await bridge.send("get_log", {"count": count})


async def execute_console_cmd(bridge, cmd: str) -> dict:
    """Execute a UE console command via GEngine->Exec."""
    return await bridge.send("execute_console_cmd", {"cmd": cmd})
