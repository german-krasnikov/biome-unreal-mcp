"""MCP server entry point for biome-unreal-mcp."""
from biome_mcp.mcp.compose import CompactMCP, forbid_extra_properties, strip_titles

from .bridge import UnrealBridge
from .tools._generated_server import register_all

mcp = CompactMCP(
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
