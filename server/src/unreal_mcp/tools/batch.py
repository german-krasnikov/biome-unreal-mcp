"""Batch execution tool — thin bridge wrapper with metrics."""
from __future__ import annotations

import json


async def batch(bridge, commands: str) -> dict:
    """Execute multiple commands atomically in a single FScopedTransaction."""
    result = await bridge.send("batch", {"commands": commands})
    try:
        cmds = json.loads(commands)
        n = len(cmds) if isinstance(cmds, list) else 1
        rtt_saved = max(0, n - 1)
        if isinstance(result, dict) and result.get("ok"):
            result["_metrics"] = f"batch: {n} cmds, {rtt_saved} rtt saved"
    except (json.JSONDecodeError, TypeError):
        pass
    return result
