"""MCP server entry point for biome-unreal-mcp."""
from __future__ import annotations

import argparse
import logging
from contextlib import asynccontextmanager

from biome_editor.engine_profile import create_engine_server, register_engine_surface
from biome_mcp.errors import BiomeError
from biome_mcp.mcp.agent_surface import AgentMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_context
from fastmcp.server.middleware import Middleware

from . import __version__
from .bridge import UnrealBridge
from .skills import BATCH_SKILL
from .tools._generated_catalog import TOOL_CATALOG
from .tools._generated_server import register_all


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


def create_server(bridge: UnrealBridge | None = None, *, compact: bool = False) -> AgentMCP:
    bridge = UnrealBridge(auto_connect=True) if bridge is None else bridge

    @asynccontextmanager
    async def lifespan(_server):
        try:
            try:
                await bridge.connect()
            except BiomeError as exc:
                logging.getLogger(__name__).info("Waiting for Unreal Editor: %s", exc)
            yield
        finally:
            await bridge.close()

    server = create_engine_server(
        "biome-unreal-mcp", version=__version__, catalog=TOOL_CATALOG, compact=compact,
        lifespan=lifespan, middleware=[_ValidateToolArguments()],
    )
    tree_format = "json" if compact else "legacy"
    server.catalog["get_scene_tree"]["args"]["format"]["default"] = tree_format
    register_all(server, bridge, tree_format=tree_format)
    register_engine_surface(server, batch=BATCH_SKILL)
    return server


_bridge = UnrealBridge(auto_connect=True)
mcp = create_server(_bridge)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="unreal-biome-mcp serve")
    parser.add_argument("--profile", choices=("full", "compact"), default="full")
    options = parser.parse_args(argv)
    server = create_server(compact=True) if options.profile == "compact" else mcp
    server.run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
