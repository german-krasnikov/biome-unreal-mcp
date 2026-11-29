"""MCP server entry point for biome-unreal-mcp."""
from __future__ import annotations

import re
from typing import Any

from biome_mcp.mcp.compose import CompactMCP, forbid_extra_properties, strip_titles
from mcp.server.mcpserver.exceptions import ToolError

from .bridge import UnrealBridge
from .tools._generated_server import register_all

_FIELD_REQUIRED_RE = re.compile(r"(\w+)\n  Field required")


class UnrealMCP(CompactMCP):
    """CompactMCP with required-arg errors normalized to 'missing required args'."""

    async def call_tool(self, name: str, arguments: dict[str, Any], context=None) -> Any:
        try:
            return await super().call_tool(name, arguments, context)
        except ToolError as exc:
            msg = str(exc)
            missing = _FIELD_REQUIRED_RE.findall(msg)
            if missing:
                raise ToolError(f"missing required args: {', '.join(missing)}") from exc
            raise


mcp = UnrealMCP(
    "biome-unreal-mcp",
    schema_hooks=[strip_titles, forbid_extra_properties],
    reject_unknown_args=True,
)
_bridge = UnrealBridge()

register_all(mcp, _bridge)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
