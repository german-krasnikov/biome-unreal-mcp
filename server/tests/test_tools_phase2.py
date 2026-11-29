"""Phase 2 tests — scene/actor/transform/component tools."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from unittest.mock import MagicMock as MCPServer

from unreal_mcp.tools import register_all
from unreal_mcp.tools.scene import get_scene_tree, load_level, save_level, get_world_info
from unreal_mcp.tools.actors import (
    create_actor, delete_actor, get_actor, set_actor_property, rename_actor,
)
from unreal_mcp.tools.transform import (
    get_transform, set_transform, set_position, set_rotation, set_scale,
)
from unreal_mcp.tools.components import (
    add_component, remove_component, get_component, list_components,
)
from unreal_mcp.adapters.transform_adapter import UnrealTransformAdapter
from unreal_mcp.adapters.scene_adapter import UnrealSceneAdapter


@pytest.fixture
def mock_bridge():
    b = MagicMock()
    b.send = AsyncMock()
    return b


# --- Tool registry ---

async def test_all_phase2_tools_registered(mock_bridge):
    """register_all wires all 24 Phase 2 tools into MCPServer."""
    mcp = MCPServer("test")
    register_all(mcp, mock_bridge)
    names = {t.name for t in await mcp.list_tools()}
    phase2_tools = {
        "get_scene_tree", "load_level", "save_level", "get_world_info",
        "create_actor", "delete_actor", "get_actor", "set_actor_property", "rename_actor",
        "get_transform", "set_transform", "set_position", "set_rotation", "set_scale",
        "add_component", "remove_component", "get_component", "list_components",
        "get_log", "execute_console_cmd",
        "ping", "get_version", "sync_ue", "get_compile_status",
    }
    assert phase2_tools <= names, f"Missing tools: {phase2_tools - names}"


# --- Scene tools ---

async def test_get_scene_tree_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Label: Floor\\nClass: StaticMeshActor"}
    result = await get_scene_tree(mock_bridge, depth=2)
    mock_bridge.send.assert_called_once_with("get_scene_tree", {"depth": 2})
    assert result["ok"] is True


async def test_load_level_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await load_level(mock_bridge, path="/Game/Maps/Level1")
    mock_bridge.send.assert_called_once_with("load_level", {"path": "/Game/Maps/Level1"})
    assert result["ok"] is True


async def test_save_level_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await save_level(mock_bridge)
    mock_bridge.send.assert_called_once_with("save_level", {})
    assert result["ok"] is True


async def test_get_world_info_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "World: TestLevel Actors: 42"}
    result = await get_world_info(mock_bridge)
    mock_bridge.send.assert_called_once_with("get_world_info", {})
    assert "TestLevel" in result["data"]


# --- Actor tools ---

async def test_create_actor_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Tank"}
    result = await create_actor(mock_bridge, class_name="StaticMeshActor", label="Tank")
    mock_bridge.send.assert_called_once_with(
        "create_actor", {"class_name": "StaticMeshActor", "label": "Tank"}
    )
    assert result["ok"] is True


async def test_delete_actor_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await delete_actor(mock_bridge, label="Tank")
    mock_bridge.send.assert_called_once_with("delete_actor", {"label": "Tank"})
    assert result["ok"] is True


async def test_get_actor_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Label: Tank\\nLocation: 0,0,100"}
    result = await get_actor(mock_bridge, label="Tank")
    mock_bridge.send.assert_called_once_with("get_actor", {"label": "Tank"})
    assert result["ok"] is True


async def test_set_actor_property_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_actor_property(
        mock_bridge, label="Tank", prop="bHidden", value="true"
    )
    mock_bridge.send.assert_called_once_with(
        "set_actor_property", {"label": "Tank", "prop": "bHidden", "value": "true"}
    )
    assert result["ok"] is True


async def test_rename_actor_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await rename_actor(mock_bridge, label="Tank", new_label="HeavyTank")
    mock_bridge.send.assert_called_once_with(
        "rename_actor", {"label": "Tank", "new_label": "HeavyTank"}
    )
    assert result["ok"] is True


# --- Transform tools ---

async def test_get_transform_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "X:0 Y:0 Z:100"}
    result = await get_transform(mock_bridge, label="Tank")
    mock_bridge.send.assert_called_once_with("get_transform", {"label": "Tank"})
    assert "Z:100" in result["data"]


async def test_set_transform_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_transform(
        mock_bridge, label="Tank",
        location=[0.0, 0.0, 100.0], rotation=[0.0, 0.0, 0.0], scale=[1.0, 1.0, 1.0],
    )
    mock_bridge.send.assert_called_once_with("set_transform", {
        "label": "Tank",
        "location": [0.0, 0.0, 100.0],
        "rotation": [0.0, 0.0, 0.0],
        "scale": [1.0, 1.0, 1.0],
    })
    assert result["ok"] is True


async def test_set_position_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_position(mock_bridge, label="Tank", x=10.0, y=20.0, z=30.0)
    mock_bridge.send.assert_called_once_with(
        "set_position", {"label": "Tank", "x": 10.0, "y": 20.0, "z": 30.0}
    )
    assert result["ok"] is True


async def test_set_rotation_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_rotation(mock_bridge, label="Tank", pitch=0.0, yaw=90.0, roll=0.0)
    mock_bridge.send.assert_called_once_with(
        "set_rotation", {"label": "Tank", "pitch": 0.0, "yaw": 90.0, "roll": 0.0}
    )
    assert result["ok"] is True


async def test_set_scale_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_scale(mock_bridge, label="Tank", x=2.0, y=2.0, z=2.0)
    mock_bridge.send.assert_called_once_with(
        "set_scale", {"label": "Tank", "x": 2.0, "y": 2.0, "z": 2.0}
    )
    assert result["ok"] is True


# --- Component tools ---

async def test_add_component_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await add_component(mock_bridge, label="Tank", component_type="PointLightComponent")
    mock_bridge.send.assert_called_once_with(
        "add_component", {"label": "Tank", "component_type": "PointLightComponent"}
    )
    assert result["ok"] is True


async def test_remove_component_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await remove_component(
        mock_bridge, label="Tank", component_name="PointLightComponent0"
    )
    mock_bridge.send.assert_called_once_with(
        "remove_component", {"label": "Tank", "component_name": "PointLightComponent0"}
    )
    assert result["ok"] is True


async def test_get_component_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Intensity: 1000.0"}
    result = await get_component(
        mock_bridge, label="Tank", component_name="PointLightComponent0"
    )
    mock_bridge.send.assert_called_once_with(
        "get_component", {"label": "Tank", "component_name": "PointLightComponent0"}
    )
    assert "Intensity" in result["data"]


async def test_list_components_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {
        "ok": True, "data": "StaticMeshComponent0\\nPointLightComponent0",
    }
    result = await list_components(mock_bridge, label="Tank")
    mock_bridge.send.assert_called_once_with("list_components", {"label": "Tank"})
    assert result["ok"] is True


# --- Adapter tests ---

async def test_transform_adapter_get(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "X:0 Y:0 Z:100"}
    adapter = UnrealTransformAdapter(mock_bridge)
    result = await adapter.get_transform("Tank")
    mock_bridge.send.assert_called_once_with("get_transform", {"label": "Tank"})
    assert result["data"] == "X:0 Y:0 Z:100"


async def test_transform_adapter_set(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    adapter = UnrealTransformAdapter(mock_bridge)
    result = await adapter.set_transform("Tank", position=[0.0, 0.0, 100.0])
    mock_bridge.send.assert_called_once()
    assert result["ok"] is True


async def test_scene_adapter_get_tree(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Floor|StaticMeshActor"}
    adapter = UnrealSceneAdapter(mock_bridge)
    result = await adapter.get_tree()
    mock_bridge.send.assert_called_once_with("get_scene_tree", {"depth": -1})
    assert "Floor" in result["data"]
