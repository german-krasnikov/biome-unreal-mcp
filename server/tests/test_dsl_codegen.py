"""Phase 4 TDD tests — DSL codegen from unreal-tools.biome.

Red phase: written before implementation; every test must FAIL initially.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
DSL_DIR = PROJECT_ROOT / "dsl"
BIOME_FILE = DSL_DIR / "unreal-tools.biome"
GENERATED_CATALOG = PROJECT_ROOT / "server" / "src" / "unreal_mcp" / "tools" / "_generated_catalog.py"
GENERATED_SERVER = PROJECT_ROOT / "server" / "src" / "unreal_mcp" / "tools" / "_generated_server.py"
GENERATED_CPP_ROUTER = PROJECT_ROOT / "unreal-plugin" / "Source" / "BiomeMCP" / "Private" / "Generated" / "CommandRouter.g.cpp"
GENERATED_CPP_ROSTER = PROJECT_ROOT / "unreal-plugin" / "Source" / "BiomeMCP" / "Private" / "Generated" / "ToolRoster.g.cpp"


def test_biome_file_has_107_tools(parsed_unreal_tools):
    """unreal-tools.biome must define all 107 tools."""
    tools = parsed_unreal_tools
    assert len(tools) == 107, f"Expected 107 tools, got {len(tools)}"


def test_biome_has_all_categories(parsed_unreal_tools):
    """All 22 categories must be present."""
    tools = parsed_unreal_tools
    cats = {t["category"] for t in tools}
    expected = {
        "SCENE", "ACTORS", "TRANSFORM", "COMPONENTS",
        "MATERIALS", "ANIMATION", "VFX", "TIMELINE",
        "BLUEPRINT", "VIEWPORT", "CONSOLE", "PLAY",
        "ASSETS", "SYSTEM", "DELEGATES", "EDITOR",
        "FILES", "SETTINGS", "VERIFY", "TESTING",
        "BATCH", "META",
    }
    assert expected == cats, f"Category mismatch: {cats ^ expected}"


def test_all_tools_have_forward(parsed_unreal_tools):
    """Every tool must have FORWARD set (all go to C++ plugin)."""
    tools = parsed_unreal_tools
    without = [t["name"] for t in tools if not t.get("forward")]
    assert without == [], f"Tools missing FORWARD: {without}"


def test_all_tools_have_handler(parsed_unreal_tools):
    """Every tool must specify a HANDLER."""
    tools = parsed_unreal_tools
    without = [t["name"] for t in tools if not t.get("handler")]
    assert without == [], f"Tools missing HANDLER: {without}"


def test_generate_py_runs_without_error(dsl_compiler):
    """python dsl/generate.py must exit 0."""
    result = subprocess.run(
        [sys.executable, "dsl/generate.py"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"generate.py failed:\n{result.stderr}"


def test_generated_catalog_exists():
    """The generated Python catalog must be committed."""
    assert GENERATED_CATALOG.exists(), "Missing _generated_catalog.py"


def test_generated_catalog_has_107_tools():
    """Generated catalog dict must have 107 entries."""
    content = GENERATED_CATALOG.read_text()
    ns: dict = {}
    exec(compile(content, "<generated>", "exec"), ns)  # noqa: S102
    catalog = ns.get("TOOL_CATALOG", {})
    assert len(catalog) == 107, f"Expected 107 tools in TOOL_CATALOG, got {len(catalog)}"


def test_generated_server_has_107_tools():
    """Generated server must register all 107 tools via @mcp.tool(output_schema=None)."""
    content = GENERATED_SERVER.read_text()
    assert content.count("@mcp.tool(output_schema=None)") == 107, (
        f"Expected 107 @mcp.tool(output_schema=None) in _generated_server.py, got {content.count('@mcp.tool(output_schema=None)')}"
    )


def test_generated_server_has_register_all():
    """Generated server must define register_all(mcp, bridge)."""
    content = GENERATED_SERVER.read_text()
    assert "def register_all(mcp, bridge):" in content


def test_generated_cpp_router_exists():
    """The generated C++ router must be committed."""
    assert GENERATED_CPP_ROUTER.exists(), "Missing CommandRouter.g.cpp"


def test_generated_cpp_router_has_all_commands():
    """The committed router and generated MCP server must agree on wire commands."""
    routed = re.findall(r'Cmd == TEXT\("([^"]+)"\)', GENERATED_CPP_ROUTER.read_text())
    forwarded = re.findall(r'bridge.send\("([^"]+)"', GENERATED_SERVER.read_text())
    assert len(routed) == 107
    assert sorted(routed) == sorted(forwarded)


def test_generated_tool_roster_exists():
    """The generated C++ roster must be committed."""
    assert GENERATED_CPP_ROSTER.exists(), "Missing ToolRoster.g.cpp"


def test_generated_server_uses_command_result():
    """_generated_server.py must use CommandResult, not json.dumps."""
    src = GENERATED_SERVER.read_text()
    assert "CommandResult" in src, "CommandResult not found in generated server"
    assert "json.dumps" not in src, "json.dumps still present — not migrated to CommandResult"


def test_content_lock_exists():
    """T11: dsl/content-lock.json must exist."""
    lock_path = PROJECT_ROOT / "dsl" / "content-lock.json"
    assert lock_path.exists(), "dsl/content-lock.json missing — run python dsl/generate.py"


def test_content_lock_matches_generated_files():
    """The committed sources and outputs must match the content lock."""
    subprocess.run([sys.executable, str(DSL_DIR / "check_content_lock.py")], check=True)


def test_biome_project_exists():
    """T11: dsl/biome.project pin file must exist."""
    assert (PROJECT_ROOT / "dsl" / "biome.project").exists(), "dsl/biome.project missing"


def test_generate_check_passes_after_generate(dsl_compiler):
    """python dsl/generate.py --check must exit 0 immediately after generate."""
    subprocess.run([sys.executable, "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    result = subprocess.run(
        [sys.executable, "dsl/generate.py", "--check"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"--check failed after generate:\n{result.stdout}\n{result.stderr}"
