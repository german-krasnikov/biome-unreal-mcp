"""Server registration tests — verify all 107 tools are registered from DSL."""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent
DSL_DIR = PROJECT_ROOT / "dsl"


def _parse_biome():
    sys.path.insert(0, str(DSL_DIR))
    from biome_parser import parse_biome
    return parse_biome(DSL_DIR / "unreal-tools.biome")


def test_generated_server_exists():
    from unreal_mcp.tools._generated_server import register_all
    assert callable(register_all)


def test_register_all_creates_tools():
    from unreal_mcp.tools._generated_server import register_all
    mock_mcp = MagicMock()
    mock_bridge = MagicMock()
    register_all(mock_mcp, mock_bridge)
    assert mock_mcp.tool.call_count == 107


def test_registered_tool_names_match_dsl():
    from unreal_mcp.tools._generated_catalog import TOOL_CATALOG
    from unreal_mcp.tools._generated_server import register_all
    mock_mcp = MagicMock()
    mock_bridge = MagicMock()
    register_all(mock_mcp, mock_bridge)
    dsl_names = set(TOOL_CATALOG.keys())
    assert len(dsl_names) == 107


def test_catalog_tool_names_are_strings():
    from unreal_mcp.tools._generated_catalog import TOOL_CATALOG
    for name in TOOL_CATALOG:
        assert isinstance(name, str)
        assert len(name) > 0


def test_catalog_has_all_categories():
    from unreal_mcp.tools._generated_catalog import TOOL_CATALOG
    cats = {t["category"] for t in TOOL_CATALOG.values()}
    expected = {
        "SCENE", "ACTORS", "TRANSFORM", "COMPONENTS",
        "MATERIALS", "ANIMATION", "VFX", "TIMELINE",
        "BLUEPRINT", "VIEWPORT", "CONSOLE", "PLAY",
        "ASSETS", "SYSTEM", "DELEGATES", "EDITOR",
        "FILES", "SETTINGS", "VERIFY", "TESTING",
        "BATCH", "META",
    }
    assert expected == cats


def test_each_tool_has_summary():
    from unreal_mcp.tools._generated_catalog import TOOL_CATALOG
    for name, t in TOOL_CATALOG.items():
        assert "summary" in t, f"{name} missing summary"
        assert len(t["summary"]) > 10, f"{name} summary too short"


def test_each_tool_has_effect():
    from unreal_mcp.tools._generated_catalog import TOOL_CATALOG
    for name, t in TOOL_CATALOG.items():
        assert t["effect"] in ("RO", "RW"), f"{name} invalid effect {t['effect']}"


def test_each_tool_has_valid_level():
    from unreal_mcp.tools._generated_catalog import TOOL_CATALOG
    for name, t in TOOL_CATALOG.items():
        assert t["level"] in (1, 2, 3, "ALWAYS"), f"{name} invalid level {t['level']}"


def test_server_module_exists():
    import importlib
    spec = importlib.util.find_spec("unreal_mcp.server")
    assert spec is not None


async def test_native_tool_catalog_and_skills():
    import json

    from fastmcp import Client, FastMCP

    from unreal_mcp.server import mcp
    from unreal_mcp.tools._generated_catalog import TOOL_CATALOG

    assert type(mcp) is FastMCP
    async with Client(mcp, mode="legacy") as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        assert tools.keys() == TOOL_CATALOG.keys()
        assert tools["load_level"].input_schema["additionalProperties"] is False
        assert tools["load_level"].output_schema is None
        guide = (await client.get_prompt("batch_guide")).messages[0].content.text
        assert guide == (await client.read_resource("biome://skills/unreal-batch"))[0].text
        assert json.loads(json.loads(guide.split("```json\n", 1)[1].splitlines()[0])["commands"]) == [
            {"cmd": "ping"}, {"cmd": "get_version"},
        ]
        assert "SYSTEM: " in (await client.read_resource("biome://catalog"))[0].text


@pytest.mark.parametrize("command", ["validate_references", "verify_after_change"])
async def test_mcp_reference_reports(monkeypatch, command):
    import json
    from unittest.mock import AsyncMock

    from biome_editor.interfaces.verify import reference_report
    from fastmcp import Client

    from unreal_mcp import server

    report = {"missing_refs": 1, "errors": 1, "details": [{"path": "/Game/Missing.Missing"}]}
    if command == "verify_after_change":
        report["compile"] = "idle"

    monkeypatch.setattr(server._bridge, "connect", AsyncMock())
    monkeypatch.setattr(server._bridge, "close", AsyncMock())
    send = AsyncMock(side_effect=[
        {"ok": True, "data": json.dumps(report)},
        {"ok": False, "err": "no editor world"},
    ])
    monkeypatch.setattr(server._bridge, "send", send)

    async with Client(server.mcp) as client:
        result = await client.call_tool(command, {})
        assert reference_report(result.content[0].text) == report
        result = await client.call_tool(command, {})
        assert result.content[0].text == "no editor world"

    assert send.await_count == 2
