"""Codegen: parse unreal-tools.biome + protocol.biome → generated Python + C++ files.

Outputs:
  server/src/unreal_mcp/tools/_generated_catalog.py
  server/src/unreal_mcp/tools/_generated_server.py
  unreal-plugin/Source/BiomeMCP/Private/Generated/CommandRouter.g.cpp
  unreal-plugin/Source/BiomeMCP/Private/Generated/ToolRoster.g.cpp
  server/src/unreal_mcp/tools/_generated_protocol.py         (via generate_protocol)
  unreal-plugin/Source/BiomeMCP/Public/ProtocolConstants.h   (via generate_protocol)

Usage:
    python dsl/generate.py
    python dsl/generate.py --check   # verify generated files match disk, exit 0/1
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import biome_parser  # noqa: E402
from generate_catalog import (  # noqa: E402
    generate_catalog, generate_server, generate_cpp_router, generate_cpp_tool_roster,
    generate_blast, generate_effort_levels, generate_expect,
    generate_help, generate_reads, generate_tags,
    generate_settings_py, generate_settings_cpp,
)
from generate_protocol import (  # noqa: E402
    generate_protocol_py, generate_protocol_cpp,
    _DEFAULT_PROTOCOL_BIOME, _DEFAULT_PY_OUT, _DEFAULT_CPP_OUT,
)

_ROOT = Path(__file__).parent.parent
_LOCK_FILE = Path(__file__).parent / "content-lock.json"
_LOCK_TARGETS = [
    "server/src/unreal_mcp/tools/_generated_server.py",
    "server/src/unreal_mcp/tools/_generated_catalog.py",
    "server/src/unreal_mcp/tools/_generated_protocol.py",
    "unreal-plugin/Source/BiomeMCP/Private/Generated/CommandRouter.g.cpp",
    "unreal-plugin/Source/BiomeMCP/Private/Generated/ToolRoster.g.cpp",
]
_LOCK_SOURCES = [
    "dsl/unreal-tools.biome",
    "dsl/protocol.biome",
]

_DEFAULT_BIOME = Path(__file__).parent / "unreal-tools.biome"
_DEFAULT_SETTINGS_BIOME = Path(__file__).parent / "settings.biome"
_DEFAULT_OUT = Path(__file__).parent.parent / "server" / "src" / "unreal_mcp" / "tools"
_DEFAULT_ROUTER_OUT = (
    Path(__file__).parent.parent
    / "unreal-plugin" / "Source" / "BiomeMCP" / "Private" / "Generated"
)


def _sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _write_content_lock() -> None:
    """Write dsl/content-lock.json with SHA256 of tracked source and target files."""
    lock = {
        "schema": 1,
        "sources": {p: _sha256(_ROOT / p) for p in _LOCK_SOURCES if (_ROOT / p).exists()},
        "targets": {p: _sha256(_ROOT / p) for p in _LOCK_TARGETS if (_ROOT / p).exists()},
    }
    _LOCK_FILE.write_text(json.dumps(lock, indent=2) + "\n")


def _check_file(path: Path, expected: str) -> str | None:
    if not path.exists():
        return f"MISSING: {path}"
    if path.read_text() != expected:
        return f"STALE: {path}"
    return None


def check_mode(biome: Path, out_dir: Path, router_out: Path) -> int:
    tools = biome_parser.parse_biome(biome)
    consts = biome_parser.parse_protocol(_DEFAULT_PROTOCOL_BIOME)
    settings_data = biome_parser.parse_settings(_DEFAULT_SETTINGS_BIOME)

    checks = [
        (out_dir / "_generated_catalog.py", generate_catalog(tools)),
        (out_dir / "_generated_server.py", generate_server(tools)),
        (out_dir / "_generated_blast.py", generate_blast(tools)),
        (out_dir / "_generated_effort_levels.py", generate_effort_levels(tools)),
        (out_dir / "_generated_expect.py", generate_expect(tools)),
        (out_dir / "_generated_help.py", generate_help(tools)),
        (out_dir / "_generated_reads.py", generate_reads(tools)),
        (out_dir / "_generated_tags.py", generate_tags(tools)),
        (out_dir / "_generated_settings.py", generate_settings_py(settings_data)),
        (router_out / "CommandRouter.g.cpp", generate_cpp_router(tools)),
        (router_out / "ToolRoster.g.cpp", generate_cpp_tool_roster(tools)),
        (router_out / "BiomeMCPSettingsSchema.g.h", generate_settings_cpp(settings_data)),
        (Path(_DEFAULT_PY_OUT), generate_protocol_py(consts)),
    ]
    issues = [_check_file(p, c) for p, c in checks]
    issues = [i for i in issues if i]
    if issues:
        print(f"stale files={len(issues)}")
        for i in issues:
            print(f"  {i}")
        return 1
    print(f"ok up-to-date ({len(checks)} files verified)")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate tool catalog from unreal-tools.biome")
    ap.add_argument("--biome", default=str(_DEFAULT_BIOME))
    ap.add_argument("--out-dir", default=str(_DEFAULT_OUT))
    ap.add_argument("--router-out", default=str(_DEFAULT_ROUTER_OUT))
    ap.add_argument("--check", action="store_true", help="Verify generated files are up-to-date")
    args = ap.parse_args()

    biome = Path(args.biome)
    out = Path(args.out_dir)
    router_out = Path(args.router_out)

    if args.check:
        sys.exit(check_mode(biome, out, router_out))

    out.mkdir(parents=True, exist_ok=True)
    router_out.mkdir(parents=True, exist_ok=True)

    tools = biome_parser.parse_biome(biome)
    print(f"Parsed {len(tools)} tools from {biome}")

    # Python output
    catalog_path = out / "_generated_catalog.py"
    catalog_path.write_text(generate_catalog(tools))
    print(f"  → {catalog_path}")

    server_path = out / "_generated_server.py"
    server_path.write_text(generate_server(tools))
    print(f"  → {server_path}")

    for name, gen_fn in [
        ("_generated_blast.py", generate_blast),
        ("_generated_effort_levels.py", generate_effort_levels),
        ("_generated_expect.py", generate_expect),
        ("_generated_help.py", generate_help),
        ("_generated_reads.py", generate_reads),
        ("_generated_tags.py", generate_tags),
    ]:
        p = out / name
        p.write_text(gen_fn(tools))
        print(f"  → {p}")

    # C++ output
    router_path = router_out / "CommandRouter.g.cpp"
    router_path.write_text(generate_cpp_router(tools))
    print(f"  → {router_path}")

    roster_path = router_out / "ToolRoster.g.cpp"
    roster_path.write_text(generate_cpp_tool_roster(tools))
    print(f"  → {roster_path}")

    # Settings
    settings_data = biome_parser.parse_settings(_DEFAULT_SETTINGS_BIOME)
    settings_py_path = out / "_generated_settings.py"
    settings_py_path.write_text(generate_settings_py(settings_data))
    print(f"  → {settings_py_path}")

    settings_cpp_path = router_out / "BiomeMCPSettingsSchema.g.h"
    settings_cpp_path.write_text(generate_settings_cpp(settings_data))
    print(f"  → {settings_cpp_path}")

    # Protocol (re-run protocol generator for consistency)
    consts = biome_parser.parse_protocol(_DEFAULT_PROTOCOL_BIOME)
    py_out = Path(_DEFAULT_PY_OUT)
    py_out.write_text(generate_protocol_py(consts))
    print(f"  → {py_out}")

    cpp_out = Path(_DEFAULT_CPP_OUT)
    cpp_out.parent.mkdir(parents=True, exist_ok=True)
    cpp_out.write_text(generate_protocol_cpp(consts))
    print(f"  → {cpp_out}")

    _write_content_lock()
    print(f"Done. {len(tools)} tools generated.")


if __name__ == "__main__":
    main()
