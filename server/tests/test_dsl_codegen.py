"""Phase 4 TDD tests — DSL codegen from unreal-tools.biome.

Red phase: written before implementation; every test must FAIL initially.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent
DSL_DIR = PROJECT_ROOT / "dsl"
BIOME_FILE = DSL_DIR / "unreal-tools.biome"
GENERATED_CATALOG = PROJECT_ROOT / "server" / "src" / "unreal_mcp" / "tools" / "_generated_catalog.py"
GENERATED_SERVER = PROJECT_ROOT / "server" / "src" / "unreal_mcp" / "tools" / "_generated_server.py"
GENERATED_CPP_ROUTER = PROJECT_ROOT / "unreal-plugin" / "Source" / "BiomeMCP" / "Private" / "Generated" / "CommandRouter.g.cpp"
GENERATED_CPP_ROSTER = PROJECT_ROOT / "unreal-plugin" / "Source" / "BiomeMCP" / "Private" / "Generated" / "ToolRoster.g.cpp"


def _parse_biome():
    """Parse unreal-tools.biome using biome_parser."""
    import sys
    sys.path.insert(0, str(DSL_DIR))
    from biome_parser import parse_biome
    return parse_biome(BIOME_FILE)


def test_biome_file_has_107_tools():
    """unreal-tools.biome must define all 107 tools."""
    tools = _parse_biome()
    assert len(tools) == 107, f"Expected 107 tools, got {len(tools)}"


def test_biome_has_all_categories():
    """All 22 categories must be present."""
    tools = _parse_biome()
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


def test_all_tools_have_forward():
    """Every tool must have FORWARD set (all go to C++ plugin)."""
    tools = _parse_biome()
    without = [t["name"] for t in tools if not t.get("forward")]
    assert without == [], f"Tools missing FORWARD: {without}"


def test_all_tools_have_handler():
    """Every tool must specify a HANDLER."""
    tools = _parse_biome()
    without = [t["name"] for t in tools if not t.get("handler")]
    assert without == [], f"Tools missing HANDLER: {without}"


def test_generate_py_runs_without_error():
    """python dsl/generate.py must exit 0."""
    result = subprocess.run(
        ["python", "dsl/generate.py"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"generate.py failed:\n{result.stderr}"


def test_generated_catalog_exists_after_generate():
    """After generate.py, _generated_catalog.py must exist."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    assert GENERATED_CATALOG.exists(), "Missing _generated_catalog.py"


def test_generated_catalog_has_107_tools():
    """Generated catalog dict must have 107 entries."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    content = GENERATED_CATALOG.read_text()
    ns: dict = {}
    exec(compile(content, "<generated>", "exec"), ns)  # noqa: S102
    catalog = ns.get("TOOL_CATALOG", {})
    assert len(catalog) == 107, f"Expected 107 tools in TOOL_CATALOG, got {len(catalog)}"


def test_generated_server_has_107_tools():
    """Generated server must register all 107 tools via @mcp.tool(output_schema=None)."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    content = GENERATED_SERVER.read_text()
    assert content.count("@mcp.tool(output_schema=None)") == 107, (
        f"Expected 107 @mcp.tool(output_schema=None) in _generated_server.py, got {content.count('@mcp.tool(output_schema=None)')}"
    )


def test_generated_server_has_register_all():
    """Generated server must define register_all(mcp, bridge)."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    content = GENERATED_SERVER.read_text()
    assert "def register_all(mcp, bridge):" in content


def test_generated_cpp_router_exists():
    """After generate.py, CommandRouter.g.cpp must exist."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    assert GENERATED_CPP_ROUTER.exists(), "Missing CommandRouter.g.cpp"


def test_generated_cpp_router_has_all_commands():
    """CommandRouter.g.cpp must reference all 57 tool commands."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    content = GENERATED_CPP_ROUTER.read_text()
    tools = _parse_biome()
    for t in tools:
        cmd = t.get("cmd") or t["name"]
        assert f'"{cmd}"' in content, f"Command {cmd!r} missing from generated router"


def test_generated_tool_roster_exists():
    """After generate.py, ToolRoster.g.cpp must exist."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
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
    """T11: SHA256 of generated targets must match content-lock.json."""
    import hashlib
    import json
    lock_path = PROJECT_ROOT / "dsl" / "content-lock.json"
    assert lock_path.exists(), "dsl/content-lock.json missing"
    lock = json.loads(lock_path.read_bytes())
    for rel_path, expected in lock.get("targets", {}).items():
        actual = "sha256:" + hashlib.sha256((PROJECT_ROOT / rel_path).read_bytes()).hexdigest()
        assert actual == expected, f"{rel_path} out of sync — run python dsl/generate.py"


def test_biome_project_exists():
    """T11: dsl/biome.project pin file must exist."""
    assert (PROJECT_ROOT / "dsl" / "biome.project").exists(), "dsl/biome.project missing"


def test_generate_check_passes_after_generate():
    """python dsl/generate.py --check must exit 0 immediately after generate."""
    subprocess.run(["python", "dsl/generate.py"], cwd=str(PROJECT_ROOT), check=True)
    result = subprocess.run(
        ["python", "dsl/generate.py", "--check"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"--check failed after generate:\n{result.stdout}\n{result.stderr}"
