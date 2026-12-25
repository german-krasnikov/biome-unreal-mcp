"""The Unreal batch guide published by both MCP and the offline CLI."""

import json

from biome_mcp.mcp.skills import BatchSkill

_EXAMPLE = json.dumps({"commands": json.dumps([{"cmd": "ping"}, {"cmd": "get_version"}])})

BATCH_SKILL = BatchSkill(
    "unreal-batch",
    "Run multiple Unreal Editor commands in a single transaction.",
    "# Unreal Editor batch commands\n"
    "Pass the JSON array as a string in the `commands` argument to `execute_batch`.\n"
    "Each item uses a public tool name as `cmd` and an optional `args` object.\n\n"
    "```json\n"
    f"{_EXAMPLE}\n```\n\n"
    "The editor attempts each row in order within one undo transaction. "
    "An editor row failure returns an MCP error (and a nonzero CLI exit) with zero-based row indices. "
    "Successful edits are not rolled back. Use undo to revert them together.\n",
)
