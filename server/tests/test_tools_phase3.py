"""Phase 3 tests — materials/animation/vfx/timeline/blueprint tools."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from unittest.mock import MagicMock as MCPServer

from unreal_mcp.tools import register_all
from unreal_mcp.tools.materials import (
    create_material, get_material, set_material_param,
    assign_material, list_material_params,
)
from unreal_mcp.tools.animation import (
    list_anims, play_anim, stop_anim, get_anim, set_anim_property,
)
from unreal_mcp.tools.vfx import (
    get_niagara, set_niagara_param, play_niagara, stop_niagara,
)
from unreal_mcp.tools.timeline import (
    get_sequence, add_track, set_key, get_keys, play_sequence, stop_sequence,
)
from unreal_mcp.tools.blueprint import (
    get_bp, list_bp_variables, set_bp_variable, compile_bp,
)
from unreal_mcp.adapters.material_adapter import UnrealMaterialAdapter
from unreal_mcp.adapters.animation_adapter import UnrealAnimationAdapter
from unreal_mcp.adapters.vfx_adapter import UnrealVFXAdapter
from unreal_mcp.adapters.timeline_adapter import UnrealTimelineAdapter


@pytest.fixture
def mock_bridge():
    b = MagicMock()
    b.send = AsyncMock()
    return b


# --- Tool registry ---

async def test_all_phase3_tools_registered(mock_bridge):
    """register_all wires all Phase 2+3 tools (~49 total)."""
    mcp = MCPServer("test")
    register_all(mcp, mock_bridge)
    names = {t.name for t in await mcp.list_tools()}
    phase3_tools = {
        "create_material", "get_material", "set_material_param",
        "assign_material", "list_material_params",
        "list_anims", "play_anim", "stop_anim", "get_anim", "set_anim_property",
        "get_niagara", "set_niagara_param", "play_niagara", "stop_niagara",
        "get_sequence", "add_track", "set_key", "get_keys",
        "play_sequence", "stop_sequence",
        "get_bp", "list_bp_variables", "set_bp_variable", "compile_bp",
    }
    assert phase3_tools <= names, f"Missing tools: {phase3_tools - names}"


# --- Material tools ---

async def test_create_material_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "created: /Game/M_Steel"}
    result = await create_material(
        mock_bridge, path="/Game/Materials/M_Steel", parent="/Engine/BasicShapes/BasicShapeMaterial"
    )
    mock_bridge.send.assert_called_once_with("create_material", {
        "path": "/Game/Materials/M_Steel",
        "parent": "/Engine/BasicShapes/BasicShapeMaterial",
    })
    assert "created:" in result["data"]


async def test_get_material_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "BaseColor:1,0,0,1 Roughness:0.5"}
    result = await get_material(mock_bridge, path="/Game/Materials/M_Steel")
    mock_bridge.send.assert_called_once_with("get_material", {"path": "/Game/Materials/M_Steel"})
    assert result["ok"] is True


async def test_set_material_param_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_material_param(
        mock_bridge, path="/Game/Materials/MI_Steel",
        param="BaseColor", value="1,0,0,1"
    )
    mock_bridge.send.assert_called_once_with("set_material_param", {
        "path": "/Game/Materials/MI_Steel",
        "param": "BaseColor",
        "value": "1,0,0,1",
    })
    assert result["ok"] is True


async def test_assign_material_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await assign_material(
        mock_bridge, label="Tank", material="/Game/Materials/M_Steel", slot=0
    )
    mock_bridge.send.assert_called_once_with("assign_material", {
        "label": "Tank", "material": "/Game/Materials/M_Steel", "slot": 0,
    })
    assert result["ok"] is True


async def test_list_material_params_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "BaseColor|vector\nRoughness|scalar"}
    result = await list_material_params(mock_bridge, path="/Game/Materials/M_Steel")
    mock_bridge.send.assert_called_once_with("list_material_params", {
        "path": "/Game/Materials/M_Steel",
    })
    assert "BaseColor" in result["data"]


# --- Animation tools ---

async def test_list_anims_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "/Game/Anims/Run\n/Game/Anims/Idle"}
    result = await list_anims(mock_bridge, label="PlayerCharacter")
    mock_bridge.send.assert_called_once_with("list_anims", {"label": "PlayerCharacter"})
    assert result["ok"] is True


async def test_play_anim_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await play_anim(
        mock_bridge, label="PlayerCharacter",
        anim_path="/Game/Anims/Run", loop=True, speed=1.5
    )
    mock_bridge.send.assert_called_once_with("play_anim", {
        "label": "PlayerCharacter",
        "anim_path": "/Game/Anims/Run",
        "loop": True,
        "speed": 1.5,
    })
    assert result["ok"] is True


async def test_stop_anim_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await stop_anim(mock_bridge, label="PlayerCharacter")
    mock_bridge.send.assert_called_once_with("stop_anim", {"label": "PlayerCharacter"})
    assert result["ok"] is True


async def test_get_anim_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Duration:2.5 FrameRate:30"}
    result = await get_anim(mock_bridge, anim_path="/Game/Anims/Run")
    mock_bridge.send.assert_called_once_with("get_anim", {"anim_path": "/Game/Anims/Run"})
    assert "Duration" in result["data"]


async def test_set_anim_property_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_anim_property(
        mock_bridge, label="PlayerCharacter", prop="Speed", value="10.0"
    )
    mock_bridge.send.assert_called_once_with("set_anim_property", {
        "label": "PlayerCharacter", "prop": "Speed", "value": "10.0",
    })
    assert result["ok"] is True


# --- VFX (Niagara) tools ---

async def test_get_niagara_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "System: NS_Fire Params: SpawnRate,Velocity"}
    result = await get_niagara(mock_bridge, label="FireActor")
    mock_bridge.send.assert_called_once_with("get_niagara", {"label": "FireActor"})
    assert "NS_Fire" in result["data"]


async def test_set_niagara_param_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_niagara_param(
        mock_bridge, label="FireActor", param="SpawnRate", value="200.0"
    )
    mock_bridge.send.assert_called_once_with("set_niagara_param", {
        "label": "FireActor", "param": "SpawnRate", "value": "200.0",
    })
    assert result["ok"] is True


async def test_play_niagara_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await play_niagara(mock_bridge, label="FireActor")
    mock_bridge.send.assert_called_once_with("play_niagara", {"label": "FireActor"})
    assert result["ok"] is True


async def test_stop_niagara_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await stop_niagara(mock_bridge, label="FireActor")
    mock_bridge.send.assert_called_once_with("stop_niagara", {"label": "FireActor"})
    assert result["ok"] is True


# --- Timeline tools ---

async def test_get_sequence_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Tracks: 3 Duration: 5.0s"}
    result = await get_sequence(mock_bridge, path="/Game/Sequences/Cinematic")
    mock_bridge.send.assert_called_once_with("get_sequence", {"path": "/Game/Sequences/Cinematic"})
    assert "Tracks" in result["data"]


async def test_add_track_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "added: track_index:0"}
    result = await add_track(
        mock_bridge, path="/Game/Sequences/Cinematic",
        track_type="MovieSceneFloatTrack", target="Tank:RelativeLocation"
    )
    mock_bridge.send.assert_called_once_with("add_track", {
        "path": "/Game/Sequences/Cinematic",
        "track_type": "MovieSceneFloatTrack",
        "target": "Tank:RelativeLocation",
    })
    assert "added:" in result["data"]


async def test_set_key_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_key(
        mock_bridge, path="/Game/Sequences/Cinematic",
        track=0, time=1.5, value="100.0"
    )
    mock_bridge.send.assert_called_once_with("set_key", {
        "path": "/Game/Sequences/Cinematic",
        "track": 0, "time": 1.5, "value": "100.0",
    })
    assert result["ok"] is True


async def test_get_keys_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "t:0.0 v:0.0\nt:1.5 v:100.0"}
    result = await get_keys(mock_bridge, path="/Game/Sequences/Cinematic", track=0)
    mock_bridge.send.assert_called_once_with("get_keys", {
        "path": "/Game/Sequences/Cinematic", "track": 0,
    })
    assert result["ok"] is True


async def test_play_sequence_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await play_sequence(
        mock_bridge, path="/Game/Sequences/Cinematic", from_time=0.5
    )
    mock_bridge.send.assert_called_once_with("play_sequence", {
        "path": "/Game/Sequences/Cinematic", "from_time": 0.5,
    })
    assert result["ok"] is True


async def test_stop_sequence_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await stop_sequence(mock_bridge, path="/Game/Sequences/Cinematic")
    mock_bridge.send.assert_called_once_with("stop_sequence", {
        "path": "/Game/Sequences/Cinematic",
    })
    assert result["ok"] is True


# --- Blueprint tools ---

async def test_get_bp_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Parent: AActor Variables: Health, Speed"}
    result = await get_bp(mock_bridge, path="/Game/BP/BP_Player")
    mock_bridge.send.assert_called_once_with("get_bp", {"path": "/Game/BP/BP_Player"})
    assert "Parent" in result["data"]


async def test_list_bp_variables_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "Health|float\nSpeed|float\nName|string"}
    result = await list_bp_variables(mock_bridge, path="/Game/BP/BP_Player")
    mock_bridge.send.assert_called_once_with("list_bp_variables", {"path": "/Game/BP/BP_Player"})
    assert "Health" in result["data"]


async def test_set_bp_variable_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    result = await set_bp_variable(
        mock_bridge, path="/Game/BP/BP_Player", variable="Health", value="200"
    )
    mock_bridge.send.assert_called_once_with("set_bp_variable", {
        "path": "/Game/BP/BP_Player", "variable": "Health", "value": "200",
    })
    assert result["ok"] is True


async def test_compile_bp_calls_bridge(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "errors:0 warnings:1"}
    result = await compile_bp(mock_bridge, path="/Game/BP/BP_Player")
    mock_bridge.send.assert_called_once_with("compile_bp", {"path": "/Game/BP/BP_Player"})
    assert "errors:0" in result["data"]


# --- Adapter tests ---

async def test_material_adapter_assign(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    adapter = UnrealMaterialAdapter(mock_bridge)
    await adapter.assign_material("Tank", "/Game/Materials/M_Metal", slot=0)
    mock_bridge.send.assert_called_once_with("assign_material", {
        "label": "Tank", "material": "/Game/Materials/M_Metal", "slot": 0,
    })


async def test_material_adapter_set_property(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    adapter = UnrealMaterialAdapter(mock_bridge)
    await adapter.set_material_property("/Game/MI_Steel", "BaseColor", "1,0,0,1")
    mock_bridge.send.assert_called_once_with("set_material_param", {
        "path": "/Game/MI_Steel", "param": "BaseColor", "value": "1,0,0,1",
    })


async def test_animation_adapter_play(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    adapter = UnrealAnimationAdapter(mock_bridge)
    await adapter.play_animation("PlayerCharacter", "/Game/Anims/Run", speed=1.0)
    mock_bridge.send.assert_called_once_with("play_anim", {
        "label": "PlayerCharacter", "anim_path": "/Game/Anims/Run",
        "loop": False, "speed": 1.0,
    })


async def test_vfx_adapter_play(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "ok"}
    adapter = UnrealVFXAdapter(mock_bridge)
    await adapter.play_particles("FireActor")
    mock_bridge.send.assert_called_once_with("play_niagara", {"label": "FireActor"})


async def test_timeline_adapter_add_track(mock_bridge):
    mock_bridge.send.return_value = {"ok": True, "data": "added: track_index:0"}
    adapter = UnrealTimelineAdapter(mock_bridge)
    await adapter.add_track("/Game/Seq/Cinematic", "MovieSceneFloatTrack", "Tank:Location")
    mock_bridge.send.assert_called_once_with("add_track", {
        "path": "/Game/Seq/Cinematic",
        "track_type": "MovieSceneFloatTrack",
        "target": "Tank:Location",
    })
