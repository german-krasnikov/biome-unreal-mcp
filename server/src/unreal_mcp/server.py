"""MCP server entry point for biome-unreal-mcp."""
from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager

from biome_mcp.errors import BiomeError
from biome_mcp.mcp.compose import apply_schema_hooks, strip_titles
from biome_mcp.mcp.skills import BatchSkill, register_skills
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_context
from fastmcp.server.middleware import Middleware

from . import __version__
from .bridge import UnrealBridge
from .tools._generated_catalog import TOOL_CATALOG
from .tools._generated_server import register_all


def _strict_schema(_name, schema):
    schema["additionalProperties"] = False


class _ValidateToolArguments(Middleware):
    async def on_call_tool(self, context, call_next):
        name = context.message.name
        tool = await get_context().fastmcp.get_tool(name)
        if tool is not None:
            arguments = context.message.arguments or {}
            unknown = sorted(arguments.keys() - tool.parameters.get("properties", {}).keys())
            if unknown:
                raise ToolError(f"unknown argument(s) for tool {name}: {', '.join(unknown)}")
            missing = [key for key in tool.parameters.get("required", ()) if key not in arguments]
            if missing:
                raise ToolError(f"missing required args: {', '.join(missing)}")
        try:
            return await call_next(context)
        except BiomeError as exc:
            raise ToolError(f"{exc.code}: {exc.message}") from exc
        except (OSError, EOFError) as exc:
            raise ToolError(f"Unreal Editor connection failed: {exc}") from exc


class _ServerBridge(UnrealBridge):
    """Connect lazily and serialize requests over the shared editor socket."""

    def __init__(self) -> None:
        super().__init__()
        self._request_lock = asyncio.Lock()

    async def send(self, cmd: str, args: dict) -> dict:
        async with self._request_lock:
            if not self.connected:
                await self.connect()
            try:
                return await super().send(cmd, args)
            except (OSError, EOFError, ValueError, asyncio.CancelledError):
                await self.close()
                raise


_bridge = _ServerBridge()


@asynccontextmanager
async def lifespan(_server):
    try:
        yield
    finally:
        await _bridge.close()


mcp = FastMCP(
    "biome-unreal-mcp", version=__version__, lifespan=lifespan, middleware=[_ValidateToolArguments()],
)
apply_schema_hooks(mcp, [strip_titles, _strict_schema])
register_all(mcp, _bridge)

_by_category: dict[str, list[str]] = {}
for _name, _info in TOOL_CATALOG.items():
    _category = _info.get("category", "OTHER")
    _by_category.setdefault(_category, []).append(_name)

_example = json.dumps({"commands": json.dumps([{"cmd": "ping"}, {"cmd": "get_version"}])})
_catalog = "\n".join(f"{category}: {', '.join(names)}" for category, names in sorted(_by_category.items()))
register_skills(
    mcp,
    batch=BatchSkill(
        "unreal-batch",
        "Run multiple Unreal Editor commands in a single transaction.",
        "# Unreal Editor batch commands\n"
        "Pass the JSON array as a string in the `commands` argument to the `batch` tool.\n"
        "Each item has a `cmd` name and an optional `args` object.\n\n"
        f"```json\n{_example}\n```\n\n"
        "The editor processes the commands in order within one FScopedTransaction.\n",
    ),
    catalog_text=_catalog,
    namespace_help={category: ", ".join(names) for category, names in _by_category.items()},
)


def main() -> None:
    mcp.run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
