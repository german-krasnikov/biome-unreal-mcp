"""CLI entry point for biome-unreal-mcp — backed by BiomeCLI."""
from __future__ import annotations

import asyncio
import sys
from typing import Any

from biome_mcp.cli.app import BiomeCLI, ToolInfo, ToolProvider
from biome_mcp.models.result import CommandResult

from . import __version__
from .constants import DEFAULT_PORT


def _make_provider() -> ToolProvider:
    from .tools._generated_catalog import TOOL_CATALOG

    class _UnrealToolProvider:
        def list_tools(self) -> list[ToolInfo]:
            return [
                ToolInfo(
                    name=name,
                    description=info.get("summary", ""),
                    input_schema={"type": "object", "properties": {}},
                    effect=info.get("effect", "RO"),
                )
                for name, info in TOOL_CATALOG.items()
            ]

        def get_tool(self, name: str) -> ToolInfo | None:
            info = TOOL_CATALOG.get(name)
            if info is None:
                return None
            return ToolInfo(
                name=name,
                description=info.get("summary", ""),
                input_schema={"type": "object", "properties": {}},
                effect=info.get("effect", "RO"),
            )

        def call_tool_sync(self, name: str, args: dict[str, Any]) -> CommandResult:
            from .bridge import UnrealBridge

            async def _run() -> CommandResult:
                bridge = UnrealBridge()
                try:
                    await bridge.connect()
                    return CommandResult.from_raw(await bridge.send(name, args))
                finally:
                    await bridge.close()

            return asyncio.run(_run())

    return _UnrealToolProvider()


def _version_handler(argv: list[str]) -> int:
    print(f"biome-unreal-mcp {__version__}")
    return 0


def _doctor_handler(argv: list[str]) -> int:
    from . import doctor
    return doctor.run_checks()


def _port_handler(argv: list[str]) -> int:
    print(DEFAULT_PORT)
    return 0


def _configure_handler(argv: list[str]) -> int:
    import argparse
    import json
    p = argparse.ArgumentParser(prog="unreal-biome-mcp configure")
    p.add_argument("--tool", default="claude-code")
    p.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = p.parse_args(argv)
    config = {
        "mcpServers": {
            "biome-unreal-mcp": {
                "command": sys.executable,
                "args": ["-m", "unreal_mcp.server"],
                "env": {"UNREAL_MCP_PORT": str(args.port)},
            }
        }
    }
    print(json.dumps(config, indent=2))
    return 0


def _build_cli() -> BiomeCLI:
    cli = BiomeCLI(
        _make_provider(),
        name="unreal-biome-mcp",
        version=__version__,
        serve=lambda: __import__("unreal_mcp.server", fromlist=["main"]).main(),
    )
    cli.add("version", _version_handler)
    cli.add("doctor", _doctor_handler)
    cli.add("port", _port_handler)
    cli.add("configure", _configure_handler)
    return cli


def main(argv: list[str] | None = None) -> None:
    _build_cli().dispatch(argv)
