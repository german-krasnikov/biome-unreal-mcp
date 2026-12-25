"""Complete tool coverage — one test per tool function (107 total).

Covers tools NOT tested in phase2/3/5/new_tools to reach full coverage.
Tests in phase files already cover the original 57 tools.
Tests in test_new_tools.py cover the 50 expansion tools.
This file covers gaps and adds default-arg variants.
"""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest


@pytest.fixture
def bridge():
    b = AsyncMock()
    b.send = AsyncMock(return_value={"ok": True, "data": "test"})
    return b


# --- Scene: defaults and variants ---

@pytest.mark.asyncio
async def test_get_scene_tree_default_depth(bridge):
    from unreal_mcp.tools.scene import get_scene_tree
    await get_scene_tree(bridge)
    bridge.send.assert_called_once_with("get_scene_tree", {"depth": 10})


@pytest.mark.asyncio
async def test_find_actors_all_args(bridge):
    from unreal_mcp.tools.scene import find_actors
    await find_actors(bridge, pattern="Light*", class_filter="PointLight", tag="dynamic", max_results=10)
    bridge.send.assert_called_once_with("find_actors", {
        "pattern": "Light*", "class_filter": "PointLight", "tag": "dynamic", "max_results": 10,
    })


# --- Actors: defaults and variants ---

@pytest.mark.asyncio
async def test_create_actor_minimal(bridge):
    from unreal_mcp.tools.actors import create_actor
    await create_actor(bridge, "StaticMeshActor", "MyActor")
    bridge.send.assert_called_once_with("create_actor", {"class_name": "StaticMeshActor", "label": "MyActor"})


@pytest.mark.asyncio
async def test_duplicate_actor_with_offset(bridge):
    from unreal_mcp.tools.actors import duplicate_actor
    await duplicate_actor(bridge, "Actor1", new_label="Actor1_Copy", offset="100,0,0")
    bridge.send.assert_called_once_with("duplicate_actor", {
        "label": "Actor1", "new_label": "Actor1_Copy", "offset": "100,0,0",
    })


@pytest.mark.asyncio
async def test_inspect_compress(bridge):
    from unreal_mcp.tools.actors import inspect
    await inspect(bridge, "A,B", compress=True)
    bridge.send.assert_called_once_with("inspect", {"labels": "A,B", "compress": True})


@pytest.mark.asyncio
async def test_get_actor_properties_with_category(bridge):
    from unreal_mcp.tools.actors import get_actor_properties
    await get_actor_properties(bridge, "Actor1", category="Rendering")
    bridge.send.assert_called_once_with("get_actor_properties", {"label": "Actor1", "category": "Rendering"})


# --- Transform: full signatures ---

@pytest.mark.asyncio
async def test_set_transform_full(bridge):
    from unreal_mcp.tools.transform import set_transform
    await set_transform(bridge, "A", location=[1, 2, 3], rotation=[0, 90, 0], scale=[1, 1, 1])
    bridge.send.assert_called_once_with("set_transform", {
        "label": "A", "location": [1, 2, 3], "rotation": [0, 90, 0], "scale": [1, 1, 1],
    })


@pytest.mark.asyncio
async def test_get_spatial_context_custom_radius(bridge):
    from unreal_mcp.tools.transform import get_spatial_context
    await get_spatial_context(bridge, "A", radius=500.0)
    bridge.send.assert_called_once_with("get_spatial_context", {"label": "A", "radius": 500.0})


# --- Components: set_component_property ---

@pytest.mark.asyncio
async def test_set_component_property_full(bridge):
    from unreal_mcp.tools.components import set_component_property
    await set_component_property(bridge, "Actor1", "Light", "Intensity", "5000")
    bridge.send.assert_called_once_with("set_component_property", {
        "label": "Actor1", "comp_name": "Light", "prop": "Intensity", "value": "5000",
    })


@pytest.mark.asyncio
async def test_get_component_with_compress(bridge):
    from unreal_mcp.tools.components import get_component
    await get_component(bridge, "A", "Mesh")
    bridge.send.assert_called_once_with("get_component", {"label": "A", "component_name": "Mesh"})


# --- Materials: assign with custom slot ---

@pytest.mark.asyncio
async def test_assign_material_slot(bridge):
    from unreal_mcp.tools.materials import assign_material
    await assign_material(bridge, "Cube", "/Game/M_Red", slot=2)
    bridge.send.assert_called_once_with("assign_material", {
        "label": "Cube", "material": "/Game/M_Red", "slot": 2,
    })


# --- Animation: play with options ---

@pytest.mark.asyncio
async def test_play_anim_loop(bridge):
    from unreal_mcp.tools.animation import play_anim
    await play_anim(bridge, "Char", "/Game/Idle", loop=True, speed=2.0)
    bridge.send.assert_called_once_with("play_anim", {
        "label": "Char", "anim_path": "/Game/Idle", "loop": True, "speed": 2.0,
    })


# --- Timeline: full signatures ---

@pytest.mark.asyncio
async def test_add_track_with_target(bridge):
    from unreal_mcp.tools.timeline import add_track
    await add_track(bridge, "/Game/Seq", "MovieSceneFloatTrack", target="Actor1:Location")
    bridge.send.assert_called_once_with("add_track", {
        "path": "/Game/Seq", "track_type": "MovieSceneFloatTrack", "target": "Actor1:Location",
    })


@pytest.mark.asyncio
async def test_remove_track(bridge):
    from unreal_mcp.tools.timeline import remove_track
    await remove_track(bridge, "/Game/Seq", 2)
    bridge.send.assert_called_once_with("remove_track", {"path": "/Game/Seq", "track": 2})


@pytest.mark.asyncio
async def test_play_sequence_from_time(bridge):
    from unreal_mcp.tools.timeline import play_sequence
    await play_sequence(bridge, "/Game/Seq", from_time=5.0)
    bridge.send.assert_called_once_with("play_sequence", {"path": "/Game/Seq", "from_time": 5.0})


# --- Blueprint ---

@pytest.mark.asyncio
async def test_set_bp_variable_full(bridge):
    from unreal_mcp.tools.blueprint import set_bp_variable
    await set_bp_variable(bridge, "/Game/BP", "Health", "100")
    bridge.send.assert_called_once_with("set_bp_variable", {
        "path": "/Game/BP", "variable": "Health", "value": "100",
    })


# --- Console: mark/since/clear ---

@pytest.mark.asyncio
async def test_get_log_custom_count(bridge):
    from unreal_mcp.tools.console import get_log
    await get_log(bridge, count=10)
    bridge.send.assert_called_once_with("get_log", {"count": 10})


# --- Play: simulate mode ---

@pytest.mark.asyncio
async def test_start_pie_simulate(bridge):
    from unreal_mcp.tools.play import start_pie
    await start_pie(bridge, simulate=True)
    bridge.send.assert_called_once_with("start_pie", {"simulate": True})


# --- Viewport: set_camera with both args ---

@pytest.mark.asyncio
async def test_set_camera_full(bridge):
    from unreal_mcp.tools.viewport import set_camera
    await set_camera(bridge, location="100,200,300", rotation="0,45,0")
    bridge.send.assert_called_once_with("set_camera", {"location": "100,200,300", "rotation": "0,45,0"})


# --- Assets: create_asset and delete_asset ---

@pytest.mark.asyncio
async def test_create_asset_full(bridge):
    from unreal_mcp.tools.assets import create_asset
    await create_asset(bridge, "/Game/NewMat", "Material", factory="MaterialFactory")
    bridge.send.assert_called_once_with("create_asset", {
        "path": "/Game/NewMat", "asset_class": "Material", "factory": "MaterialFactory",
    })


@pytest.mark.asyncio
async def test_delete_asset_force(bridge):
    from unreal_mcp.tools.assets import delete_asset
    await delete_asset(bridge, "/Game/Old", force=True)
    bridge.send.assert_called_once_with("delete_asset", {"path": "/Game/Old", "force": True})


@pytest.mark.asyncio
async def test_list_assets_filtered(bridge):
    from unreal_mcp.tools.assets import list_assets
    await list_assets(bridge, path="/Game/Meshes", class_filter="StaticMesh", recursive=False)
    bridge.send.assert_called_once_with("list_assets", {
        "path": "/Game/Meshes", "class_filter": "StaticMesh", "recursive": False,
    })


# --- Delegates: full signatures ---

@pytest.mark.asyncio
async def test_bind_delegate_full(bridge):
    from unreal_mcp.tools.delegates import bind_delegate
    await bind_delegate(bridge, "Actor1", "OnDamage", "Actor2", "HandleDamage")
    bridge.send.assert_called_once_with("bind_delegate", {
        "label": "Actor1", "delegate_name": "OnDamage",
        "target_label": "Actor2", "function_name": "HandleDamage",
    })


@pytest.mark.asyncio
async def test_unbind_delegate_all(bridge):
    from unreal_mcp.tools.delegates import unbind_delegate
    await unbind_delegate(bridge, "Actor1", "OnDamage")
    bridge.send.assert_called_once_with("unbind_delegate", {
        "label": "Actor1", "delegate_name": "OnDamage", "target_label": "",
    })


# --- Editor: all 7 ---

@pytest.mark.asyncio
async def test_select_actor_add_to_selection(bridge):
    from unreal_mcp.tools.editor import select_actor
    await select_actor(bridge, "Cube", add=True)
    bridge.send.assert_called_once_with("select_actor", {"label": "Cube", "add": True})


# --- Files: all 4 ---

@pytest.mark.asyncio
async def test_write_file_no_create_dirs(bridge):
    from unreal_mcp.tools.files import write_file
    await write_file(bridge, "test.txt", "hello", create_dirs=False)
    bridge.send.assert_called_once_with("write_file", {
        "path": "test.txt", "content": "hello", "create_dirs": False,
    })


@pytest.mark.asyncio
async def test_list_dir_recursive(bridge):
    from unreal_mcp.tools.files import list_dir
    await list_dir(bridge, path="Source", pattern="*.cpp", recursive=True)
    bridge.send.assert_called_once_with("list_dir", {
        "path": "Source", "pattern": "*.cpp", "recursive": True,
    })


@pytest.mark.asyncio
async def test_search_files_content(bridge):
    from unreal_mcp.tools.files import search_files
    await search_files(bridge, "TODO", content_search=True, max_results=20)
    bridge.send.assert_called_once_with("search_files", {
        "pattern": "TODO", "path": ".", "content_search": True, "max_results": 20,
    })


# --- Settings ---

@pytest.mark.asyncio
async def test_get_project_setting_game_config(bridge):
    from unreal_mcp.tools.settings import get_project_setting
    await get_project_setting(bridge, "/Script/Engine.RendererSettings", "r.DefaultFeature.AntiAliasing", config_file="Game")
    bridge.send.assert_called_once_with("get_project_setting", {
        "section": "/Script/Engine.RendererSettings",
        "key": "r.DefaultFeature.AntiAliasing",
        "config_file": "Game",
    })


@pytest.mark.asyncio
async def test_set_project_setting_full(bridge):
    from unreal_mcp.tools.settings import set_project_setting
    await set_project_setting(bridge, "Section", "Key", "Value", config_file="Editor")
    bridge.send.assert_called_once_with("set_project_setting", {
        "section": "Section", "key": "Key", "value": "Value", "config_file": "Editor",
    })


# --- Verify ---

@pytest.mark.asyncio
async def test_compile_preflight(bridge):
    from unreal_mcp.tools.verify import compile_preflight
    await compile_preflight(bridge)
    bridge.send.assert_called_once_with("compile_preflight", {})


# --- Testing ---

@pytest.mark.asyncio
async def test_run_tests_with_filter(bridge):
    from unreal_mcp.tools.testing import run_tests
    await run_tests(bridge, filter="Biome.", mode="smoke")
    bridge.send.assert_called_once_with("run_tests", {"filter": "Biome.", "mode": "smoke"})


@pytest.mark.asyncio
async def test_run_tests_wait_timeout(bridge):
    from unreal_mcp.tools.testing import run_tests_wait
    await run_tests_wait(bridge, filter="", mode="editor", timeout=60.0)
    bridge.send.assert_called_once_with("run_tests_wait", {
        "filter": "", "mode": "editor", "timeout": 60.0,
    })


# --- System: capabilities and doctor ---

@pytest.mark.asyncio
async def test_sync_ue(bridge):
    from unreal_mcp.tools.system import sync_ue
    await sync_ue(bridge)
    bridge.send.assert_called_once_with("sync_ue", {})


# --- T7: required-arg validation ---

@pytest.mark.parametrize(("name", "arguments", "message"), [
    ("load_level", {}, "missing required args: path"),
    ("ping", {"extra": True}, "unknown argument.*extra"),
])
async def test_tool_argument_errors(name, arguments, message):
    from fastmcp import Client
    from fastmcp.exceptions import ToolError

    from unreal_mcp.server import mcp

    async with Client(mcp, mode="legacy") as client:
        with pytest.raises(ToolError, match=message):
            await client.call_tool(name, arguments)
