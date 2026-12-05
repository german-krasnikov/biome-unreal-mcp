"""CLI entry point for biome-unreal-mcp — backed by BiomeCLI."""
from __future__ import annotations

import argparse
import asyncio
import sys
from typing import Any

from biome_mcp.cli.app import BiomeCLI, ToolInfo, ToolProvider
from biome_mcp.errors import BiomeError, ErrorCode
from biome_mcp.models.result import CommandResult

from . import __version__
from .constants import DEFAULT_PORT
from .skills import BATCH_SKILL


def _make_provider() -> ToolProvider:
    from .public_commands import prepare_public_call, validate_public_response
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

            try:
                wire, prepared = prepare_public_call(name, args)
            except ValueError as error:
                raise BiomeError(ErrorCode.INVALID_ARGUMENTS, str(error)) from error

            async def _run() -> CommandResult:
                bridge = UnrealBridge()
                try:
                    await bridge.connect()
                    response = await bridge.send(wire, prepared)
                    try:
                        validate_public_response(name, response)
                    except ValueError as error:
                        raise BiomeError(ErrorCode.UNKNOWN, str(error)) from error
                    return CommandResult.from_raw(response)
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


def _serve_handler(argv: list[str]) -> int:
    from .server import main as serve

    serve(argv)
    return 0


def _skills_handler(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="unreal-biome-mcp skills")
    parser.add_argument("name", nargs="?", choices=[BATCH_SKILL.name])
    options = parser.parse_args(argv)
    if options.name:
        sys.stdout.write(BATCH_SKILL.instructions)
    else:
        print(f"{BATCH_SKILL.name}\t{BATCH_SKILL.description}")
    return 0


def _build_cli() -> BiomeCLI:
    cli = BiomeCLI(
        _make_provider(),
        name="unreal-biome-mcp",
        version=__version__,
        serve=lambda: _serve_handler([]),
    )
    cli.registry.pop("batch", None)
    cli.add("version", _version_handler)
    cli.add("doctor", _doctor_handler)
    cli.add("port", _port_handler)
    cli.add("configure", _configure_handler)
    cli.add("skills", _skills_handler)
    return cli


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["serve"]:
        raise SystemExit(_serve_handler(args[1:]))
    _build_cli().dispatch(args)
