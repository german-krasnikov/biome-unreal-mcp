"""MCP server entry point for biome-unreal-mcp."""
try:
    from mcp.server.fastmcp import FastMCP as MCPServer
except (ModuleNotFoundError, ImportError):
    from mcp.server.mcpserver import MCPServer

from .bridge import UnrealBridge
from .tools._generated_server import register_all

mcp = MCPServer("biome-unreal-mcp")
_bridge = UnrealBridge()

register_all(mcp, _bridge)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
