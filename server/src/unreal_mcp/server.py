"""MCP server entry point for biome-ue-mcp."""
from mcp.server.fastmcp import FastMCP

from .bridge import UnrealBridge

mcp = FastMCP("biome-ue-mcp")
_bridge = UnrealBridge()


# Phase 1+: register_all(mcp, _bridge) from _generated_server.py
# Phase 0: expose a minimal ping tool directly

@mcp.tool()
async def ping() -> str:
    """Verify MCP server is alive. Does not require Unreal connection."""
    return "pong"


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
