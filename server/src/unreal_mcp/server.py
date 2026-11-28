"""MCP server entry point for biome-ue-mcp."""
from mcp.server.fastmcp import FastMCP

from .bridge import UnrealBridge
from .tools._generated_server import register_all

mcp = FastMCP("biome-ue-mcp")
_bridge = UnrealBridge()

register_all(mcp, _bridge)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
