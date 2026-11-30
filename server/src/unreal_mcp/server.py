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

# ── MCP Skills: Prompts + Resources for LLM self-discovery ──────────────

def _register_skills() -> None:
    """Register batch_guide prompt and biome://catalog resource."""
    from .tools._generated_catalog import TOOL_CATALOG

    catalog_lines = []
    by_cat: dict[str, list[str]] = {}
    for name, info in TOOL_CATALOG.items():
        cat = info.get("category", "OTHER")
        by_cat.setdefault(cat, []).append(name)
    for cat in sorted(by_cat):
        tools_str = ", ".join(by_cat[cat])
        catalog_lines.append(f"{cat}: {tools_str}")
    catalog_text = "\n".join(catalog_lines)

    @mcp.resource("biome://catalog")
    def catalog_resource() -> str:
        """Compact tool catalog grouped by category."""
        return catalog_text

    @mcp.prompt()
    def batch_guide() -> str:
        """Batch DSL syntax: send multiple commands in one call."""
        return (
            "# Batch DSL\n"
            "Send JSON array to `batch` tool:\n"
            '  [{"cmd":"ping"},{"cmd":"get_version"}]\n'
            "Each command runs in a single FScopedTransaction.\n"
            f"\n# Available categories ({len(by_cat)}):\n{catalog_text}"
        )


_register_skills()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
