"""Generate the Unreal MCP catalog or verify it with --check."""
import argparse
from pathlib import Path
import sys

import biome_parser  # noqa: E402
from generate_catalog import (  # noqa: E402
    generate_catalog, generate_server,
    generate_blast, generate_effort_levels, generate_expect,
    generate_help, generate_reads, generate_tags,
    generate_settings_py, generate_settings_cpp,
)
from generate_protocol import (  # noqa: E402
    generate_protocol_py, generate_protocol_cpp,
)

DSL = Path(__file__).resolve().parent
ROOT = DSL.parent
SOURCE = DSL / "unreal-tools.biome"
PYTHON_OUT = ROOT / "server/src/unreal_mcp/tools"
EDITOR_OUT = ROOT / "unreal-plugin/Source/BiomeMCP/Private/Generated"
sys.path.insert(0, str(ROOT.parent / "biome-game-engine-core-mcp/dsl"))
from product_codegen import content_lock, emit, run_project  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", choices=["check"])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--native", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--biome", type=Path, default=SOURCE)
    parser.add_argument("--out-dir", type=Path, default=PYTHON_OUT)
    parser.add_argument("--router-out", type=Path, default=EDITOR_OUT)
    parser.add_argument("--protocol-biome", type=Path, default=DSL / "protocol.biome")
    parser.add_argument("--settings-biome", type=Path, default=DSL / "settings.biome")
    args = parser.parse_args()
    check = args.check or args.mode == "check"
    biome, out_dir, router_out = args.biome.resolve(), args.out_dir.resolve(), args.router_out.resolve()
    inputs = [biome, args.protocol_biome.resolve(), args.settings_biome.resolve()]
    paths = dict(zip(("--biome", "--protocol-biome", "--settings-biome", "--out-dir", "--router-out"),
                     [*inputs, out_dir, router_out]))
    custom = list(paths.values()) != [SOURCE, DSL / "protocol.biome", DSL / "settings.biome", PYTHON_OUT, EDITOR_OUT]
    if not args.native:
        return run_project(DSL, check=check, source=biome, default_source=SOURCE,
                           router=router_out, default_router=EDITOR_OUT,
                           native_args=[word for k, v in paths.items() for word in (k, str(v))] if custom else [])

    tools = biome_parser.parse_biome(biome)
    consts = biome_parser.parse_protocol(inputs[1])
    settings_data = biome_parser.parse_settings(inputs[2])
    protocol_out = (EDITOR_OUT.parent.parent / "Public" if router_out == EDITOR_OUT else router_out) / "ProtocolConstants.h"
    outputs = {
        out_dir / "_generated_catalog.py": generate_catalog(tools),
        out_dir / "_generated_server.py": generate_server(tools),
        out_dir / "_generated_blast.py": generate_blast(tools),
        out_dir / "_generated_effort_levels.py": generate_effort_levels(tools),
        out_dir / "_generated_expect.py": generate_expect(tools),
        out_dir / "_generated_help.py": generate_help(tools),
        out_dir / "_generated_reads.py": generate_reads(tools),
        out_dir / "_generated_tags.py": generate_tags(tools),
        out_dir / "_generated_settings.py": generate_settings_py(settings_data),
        router_out / "BiomeMCPSettingsSchema.g.h": generate_settings_cpp(settings_data),
        out_dir / "_generated_protocol.py": generate_protocol_py(consts),
        protocol_out: generate_protocol_cpp(consts),
    }
    if not emit(outputs, check=check):
        return 1
    targets = [*outputs, *(router_out / name for name in ["ToolHandlers.g.h", "CommandRouter.g.cpp", "ToolRoster.g.cpp"])]
    if not custom:
        if not all(path.is_file() for path in targets):
            print("Missing editor output", file=sys.stderr)
            return 1
        lock = content_lock(ROOT, [DSL / "biome.project", DSL / "project.lock", *inputs], targets)
        if not emit({DSL / "content-lock.json": lock}, check=check):
            return 1
    print(f"ok ({len(targets)} files verified)" if check else f"Generated {len(targets)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
