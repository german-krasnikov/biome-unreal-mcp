"""CLI entry point for biome-unreal-mcp — backed by BiomeCLI."""
from __future__ import annotations

import sys
from typing import Any

from biome_mcp.cli.app import BiomeCLI, ToolInfo, ToolProvider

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

        def call_tool_sync(self, name: str, args: dict[str, Any]) -> Any:
            import asyncio
            from .bridge import UnrealBridge
            async def _run():
                b = UnrealBridge()
                await b.connect()
                try:
                    return await b.send(name, args)
                finally:
                    await b.close()
            return asyncio.run(_run())

    return _UnrealToolProvider()


def _version_handler(argv: list[str]) -> int:
    print(f"biome-unreal-mcp {__version__}")
    return 0


def _doctor_handler(argv: list[str]) -> int:
    from . import doctor
    results = doctor.run_checks()
    all_ok = True
    for r in results:
        mark = "✓" if r.ok else "✗"
        detail = f" — {r.detail}" if r.detail else ""
        print(f"  {mark} {r.name}{detail}")
        if not r.ok:
            all_ok = False
    return 0 if all_ok else 1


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
                "command": "uvx",
                "args": ["--from", "biome-unreal-mcp", "unreal-biome-mcp", "serve"],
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
