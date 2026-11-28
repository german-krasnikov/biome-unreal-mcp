"""Batch execution tool — thin bridge wrapper."""
from __future__ import annotations


async def batch(bridge, commands: str) -> dict:
    """Execute multiple commands atomically in a single FScopedTransaction."""
    return await bridge.send("batch", {"commands": commands})
