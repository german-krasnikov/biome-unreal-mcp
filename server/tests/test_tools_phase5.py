"""Phase 5 tests — viewport/play/assets tools + adapters."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from unittest.mock import MagicMock as MCPServer

from unreal_mcp.tools import register_all
from unreal_mcp.tools.viewport import screenshot, get_camera, set_camera
from unreal_mcp.tools.play import start_pie, stop_pie, is_playing
from unreal_mcp.tools.assets import list_assets, import_asset, get_asset_info
from unreal_mcp.adapters.viewport_adapter import UnrealViewportAdapter
from unreal_mcp.adapters.playmode_adapter import UnrealPlayModeAdapter


@pytest.fixture
def mock_bridge():
    b = MagicMock()
    b.send = AsyncMock()
    return b


# --- Tool registry ---

async def test_all_phase5_tools_registered(mock_bridge):
    """register_all wires all 57 tools including Phase 5."""
    mcp = MCPServer("test")
    register_all(mcp, mock_bridge)
    names = {t.name for t in await mcp.list_tools()}
    phase5_tools = {
        "screenshot", "get_camera", "set_camera",
        "start_pie", "stop_pie", "is_playing",
        "list_assets", "import_asset", "get_asset_info",
    }
    assert phase5_tools <= names, f"Missing tools: {phase5_tools - names}"


async def test_total_tool_count(mock_bridge):
    """register_all must register exactly 57 tools."""
    mcp = MCPServer("test")
    register_all(mcp, mock_bridge)
    names = {t.name for t in await mcp.list_tools()}
    assert len(names) == 57, f"Expected 57 tools, got {len(names)}"


# --- Viewport tools ---

async def test_screenshot_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "iVBORw0KGgo="}
    result = await screenshot(mock_bridge)
    mock_bridge.send.assert_called_once_with("screenshot", {})
    assert result["data"].startswith("iVBORw0KGgo")


async def test_get_camera_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "loc:0,0,500 rot:0,0,0 fov:90"}
    result = await get_camera(mock_bridge)
    mock_bridge.send.assert_called_once_with("get_camera", {})
    assert "loc:" in result["data"]


async def test_set_camera_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_camera(mock_bridge, location="100,200,300", rotation="0,-90,0")
    mock_bridge.send.assert_called_once_with("set_camera", {
        "location": "100,200,300", "rotation": "0,-90,0",
    })
    assert result["ok"] is True


async def test_set_camera_defaults(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    await set_camera(mock_bridge)
    mock_bridge.send.assert_called_once_with("set_camera", {"location": "", "rotation": ""})


# --- Play tools ---

async def test_start_pie_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await start_pie(mock_bridge, simulate=False)
    mock_bridge.send.assert_called_once_with("start_pie", {"simulate": False})
    assert result["ok"] is True


async def test_start_pie_simulate(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    await start_pie(mock_bridge, simulate=True)
    mock_bridge.send.assert_called_once_with("start_pie", {"simulate": True})


async def test_stop_pie_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await stop_pie(mock_bridge)
    mock_bridge.send.assert_called_once_with("stop_pie", {})
    assert result["ok"] is True


async def test_is_playing_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "playing"}
    result = await is_playing(mock_bridge)
    mock_bridge.send.assert_called_once_with("is_playing", {})
    assert result["data"] == "playing"


# --- Asset tools ---

async def test_list_assets_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "M_Steel|Material|/Game/Mats/M_Steel"}
    result = await list_assets(mock_bridge, path="/Game/Mats/", class_filter="Material")
    mock_bridge.send.assert_called_once_with("list_assets", {
        "path": "/Game/Mats/", "class_filter": "Material", "recursive": True,
    })
    assert "M_Steel" in result["data"]


async def test_list_assets_defaults(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": ""}
    await list_assets(mock_bridge)
    mock_bridge.send.assert_called_once_with("list_assets", {
        "path": "/Game/", "class_filter": "", "recursive": True,
    })


async def test_import_asset_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await import_asset(mock_bridge, source_path="/tmp/mesh.fbx", dest_path="/Game/Meshes/")
    mock_bridge.send.assert_called_once_with("import_asset", {
        "source_path": "/tmp/mesh.fbx", "dest_path": "/Game/Meshes/",
    })
    assert result["ok"] is True


async def test_get_asset_info_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Class:StaticMesh Package:/Game/SM_Cube"}
    result = await get_asset_info(mock_bridge, path="/Game/SM_Cube")
    mock_bridge.send.assert_called_once_with("get_asset_info", {"path": "/Game/SM_Cube"})
    assert "StaticMesh" in result["data"]


# --- Adapters ---

async def test_viewport_adapter_screenshot(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "png_base64": "iVBORw0KGgo="}
    adapter = UnrealViewportAdapter(mock_bridge)
    result = await adapter.screenshot()
    mock_bridge.send.assert_called_once_with("screenshot", {})
    assert isinstance(result, bytes)


async def test_viewport_adapter_get_camera(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "loc:0,0,500"}
    adapter = UnrealViewportAdapter(mock_bridge)
    await adapter.get_camera()
    mock_bridge.send.assert_called_once_with("get_camera", {})


async def test_playmode_adapter_enter(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    adapter = UnrealPlayModeAdapter(mock_bridge)
    await adapter.enter()
    mock_bridge.send.assert_called_once_with("start_pie", {"simulate": False})


async def test_playmode_adapter_exit(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    adapter = UnrealPlayModeAdapter(mock_bridge)
    await adapter.exit()
    mock_bridge.send.assert_called_once_with("stop_pie", {})


async def test_playmode_adapter_is_playing(mock_bridge):
    adapter = UnrealPlayModeAdapter(mock_bridge)
    assert adapter.is_playing is False
    mock_bridge.send.return_value = {"ok": True, "data": "playing"}
    state = await adapter.get_state()
    assert state == "playing"
    assert adapter.is_playing is True
