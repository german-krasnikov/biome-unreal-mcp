"""CLI entry point for biome-unreal-mcp."""
import argparse
import sys

from . import __version__


def _cmd_version(_args) -> int:
    print(f"biome-unreal-mcp {__version__}")
    return 0


def _cmd_doctor(_args) -> int:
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


def _cmd_port(_args) -> int:
    from .constants import DEFAULT_PORT
    print(DEFAULT_PORT)
    return 0


def _cmd_list(_args) -> int:
    from .tools._generated_catalog import TOOL_CATALOG
    for name, info in TOOL_CATALOG.items():
        print(f"  {name:30s} [{info['category']}] {info['effect']}")
    return 0


def _cmd_call(args) -> int:
    import asyncio
    import json

    from .bridge import UnrealBridge

    async def run() -> dict:
        port = args.port
        bridge = UnrealBridge(port=port)
        await bridge.connect()
        try:
            return await bridge.send(args.cmd, json.loads(args.args))
        finally:
            await bridge.close()

    result = asyncio.run(run())
    data = result.get("data", result)
    print(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False))
    return 0 if result.get("ok", True) else 1


def _cmd_configure(args) -> int:
    import json
    tool = args.tool or "claude-code"
    port = args.port
    config = {
        "mcpServers": {
            "biome-unreal-mcp": {
                "command": "uvx",
                "args": ["--from", "biome-unreal-mcp", "unreal-biome-mcp", "serve"],
                "env": {"UNREAL_MCP_PORT": str(port)},
            }
        }
    }
    print(json.dumps(config, indent=2))
    return 0


def _cmd_serve(_args) -> int:
    from .server import main
    main()
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="unreal-biome-mcp",
        description="Unreal Biome MCP — CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("version", help="Print version")
    sub.add_parser("doctor", help="Run health checks")
    sub.add_parser("port", help="Print default UE MCP port")
    sub.add_parser("list", help="List available MCP tools")
    sub.add_parser("serve", help="Start MCP server (stdio)")

    call_p = sub.add_parser("call", help="Call one UE command")
    call_p.add_argument("cmd", help="Command name")
    call_p.add_argument("--args", default="{}", help="JSON args")
    call_p.add_argument("--port", type=int, default=9800, help="Editor port")

    conf_p = sub.add_parser("configure", help="Print MCP config for AI client")
    conf_p.add_argument("--tool", default="claude-code", help="Client tool")
    conf_p.add_argument("--port", type=int, default=9800, help="Editor port")

    args = parser.parse_args(argv)

    dispatch = {
        "version": _cmd_version,
        "doctor": _cmd_doctor,
        "port": _cmd_port,
        "list": _cmd_list,
        "call": _cmd_call,
        "serve": _cmd_serve,
        "configure": _cmd_configure,
    }

    handler = dispatch.get(args.command)
    if handler:
        code = handler(args)
        sys.exit(code)
    else:
        parser.print_help()
