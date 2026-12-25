"""Tests for 50 new tools added in the expansion to 107 tools."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def bridge():
    b = MagicMock()
    b.send = AsyncMock(return_value={"ok": True, "data": "test"})
    return b


# ── Scene additions ───────────────────────────────────────────────────────────


async def test_find_actors(bridge):
    from unreal_mcp.tools.scene import find_actors
    await find_actors(bridge, pattern="Light*", class_filter="PointLight", tag="dynamic")
    bridge.send.assert_called_once_with("find_actors", {
        "pattern": "Light*", "class_filter": "PointLight",
        "tag": "dynamic", "max_results": 100,
    })


async def test_find_actors_defaults(bridge):
    from unreal_mcp.tools.scene import find_actors
    await find_actors(bridge)
    bridge.send.assert_called_once_with("find_actors", {
        "pattern": "*", "class_filter": "", "tag": "", "max_results": 100,
    })


async def test_scene_diff(bridge):
    from unreal_mcp.tools.scene import scene_diff
    await scene_diff(bridge)
    bridge.send.assert_called_once_with("scene_diff", {})


async def test_fingerprint(bridge):
    from unreal_mcp.tools.scene import fingerprint
    await fingerprint(bridge)
    bridge.send.assert_called_once_with("fingerprint", {})


# ── Actor additions ───────────────────────────────────────────────────────────


async def test_duplicate_actor(bridge):
    from unreal_mcp.tools.actors import duplicate_actor
    await duplicate_actor(bridge, label="Cube", new_label="Cube2", offset="100,0,0")
    bridge.send.assert_called_once_with("duplicate_actor", {
        "label": "Cube", "new_label": "Cube2", "offset": "100,0,0",
    })


async def test_duplicate_actor_defaults(bridge):
    from unreal_mcp.tools.actors import duplicate_actor
    await duplicate_actor(bridge, label="Cube")
    bridge.send.assert_called_once_with("duplicate_actor", {
        "label": "Cube", "new_label": "", "offset": "0,0,100",
    })


async def test_reparent_actor(bridge):
    from unreal_mcp.tools.actors import reparent_actor
    await reparent_actor(bridge, label="Child", parent_label="Parent")
    bridge.send.assert_called_once_with("reparent_actor", {
        "label": "Child", "parent_label": "Parent",
    })


async def test_describe_actor(bridge):
    from unreal_mcp.tools.actors import describe_actor
    await describe_actor(bridge, label="MyActor")
    bridge.send.assert_called_once_with("describe_actor", {"label": "MyActor"})


async def test_set_actor_hidden(bridge):
    from unreal_mcp.tools.actors import set_actor_hidden
    await set_actor_hidden(bridge, label="Cube", hidden=True)
    bridge.send.assert_called_once_with("set_actor_hidden", {
        "label": "Cube", "hidden": True,
    })


async def test_get_actor_properties(bridge):
    from unreal_mcp.tools.actors import get_actor_properties
    await get_actor_properties(bridge, label="Light", category="Rendering")
    bridge.send.assert_called_once_with("get_actor_properties", {
        "label": "Light", "category": "Rendering",
    })


async def test_inspect(bridge):
    from unreal_mcp.tools.actors import inspect
    await inspect(bridge, labels="A,B,C", compress=True)
    bridge.send.assert_called_once_with("inspect", {
        "labels": "A,B,C", "compress": True,
    })


# ── Console additions ────────────────────────────────────────────────────────


async def test_console_mark(bridge):
    from unreal_mcp.tools.console import console_mark
    await console_mark(bridge)
    bridge.send.assert_called_once_with("console_mark", {})


async def test_get_console_since(bridge):
    from unreal_mcp.tools.console import get_console_since
    await get_console_since(bridge, mark_id="m42")
    bridge.send.assert_called_once_with("get_console_since", {"mark_id": "m42"})


async def test_console_clear(bridge):
    from unreal_mcp.tools.console import console_clear
    await console_clear(bridge)
    bridge.send.assert_called_once_with("console_clear", {})


# ── Play additions ────────────────────────────────────────────────────────────


async def test_get_play_state(bridge):
    from unreal_mcp.tools.play import get_play_state
    await get_play_state(bridge)
    bridge.send.assert_called_once_with("get_play_state", {})


# ── Viewport additions ───────────────────────────────────────────────────────


async def test_screenshot_game(bridge):
    from unreal_mcp.tools.viewport import screenshot_game
    await screenshot_game(bridge)
    bridge.send.assert_called_once_with("screenshot_game", {})


# ── Asset additions ───────────────────────────────────────────────────────────


async def test_create_asset(bridge):
    from unreal_mcp.tools.assets import create_asset
    await create_asset(bridge, path="/Game/Mat", asset_class="Material")
    bridge.send.assert_called_once_with("create_asset", {
        "path": "/Game/Mat", "asset_class": "Material", "factory": "",
    })


async def test_delete_asset(bridge):
    from unreal_mcp.tools.assets import delete_asset
    await delete_asset(bridge, path="/Game/Old", force=True)
    bridge.send.assert_called_once_with("delete_asset", {
        "path": "/Game/Old", "force": True,
    })


async def test_rescan_assets(bridge):
    from unreal_mcp.tools.assets import rescan_assets
    await rescan_assets(bridge)
    bridge.send.assert_called_once_with("rescan_assets", {})


# ── Timeline additions ───────────────────────────────────────────────────────


async def test_remove_track(bridge):
    from unreal_mcp.tools.timeline import remove_track
    await remove_track(bridge, path="/Game/Seq", track=2)
    bridge.send.assert_called_once_with("remove_track", {
        "path": "/Game/Seq", "track": 2,
    })


# ── Component additions ──────────────────────────────────────────────────────


async def test_set_component_property(bridge):
    from unreal_mcp.tools.components import set_component_property
    await set_component_property(bridge, label="A", comp_name="Light", prop="Intensity", value="5000")
    bridge.send.assert_called_once_with("set_component_property", {
        "label": "A", "comp_name": "Light", "prop": "Intensity", "value": "5000",
    })


# ── Transform additions ──────────────────────────────────────────────────────


async def test_get_spatial_context(bridge):
    from unreal_mcp.tools.transform import get_spatial_context
    await get_spatial_context(bridge, label="Player", radius=500.0)
    bridge.send.assert_called_once_with("get_spatial_context", {
        "label": "Player", "radius": 500.0,
    })


# ── System additions ─────────────────────────────────────────────────────────


async def test_get_capabilities(bridge):
    from unreal_mcp.tools.system import get_capabilities
    await get_capabilities(bridge)
    bridge.send.assert_called_once_with("get_capabilities", {})


async def test_doctor(bridge):
    from unreal_mcp.tools.system import doctor
    await doctor(bridge)
    bridge.send.assert_called_once_with("doctor", {})


# ── Delegates (new module) ───────────────────────────────────────────────────


async def test_list_delegates(bridge):
    from unreal_mcp.tools.delegates import list_delegates
    await list_delegates(bridge, label="BP_Actor")
    bridge.send.assert_called_once_with("list_delegates", {"label": "BP_Actor"})


async def test_bind_delegate(bridge):
    from unreal_mcp.tools.delegates import bind_delegate
    await bind_delegate(bridge, label="A", delegate_name="OnHit",
                        target_label="B", function_name="HandleHit")
    bridge.send.assert_called_once_with("bind_delegate", {
        "label": "A", "delegate_name": "OnHit",
        "target_label": "B", "function_name": "HandleHit",
    })


async def test_unbind_delegate(bridge):
    from unreal_mcp.tools.delegates import unbind_delegate
    await unbind_delegate(bridge, label="A", delegate_name="OnHit", target_label="B")
    bridge.send.assert_called_once_with("unbind_delegate", {
        "label": "A", "delegate_name": "OnHit", "target_label": "B",
    })


async def test_unbind_delegate_all(bridge):
    from unreal_mcp.tools.delegates import unbind_delegate
    await unbind_delegate(bridge, label="A", delegate_name="OnHit")
    bridge.send.assert_called_once_with("unbind_delegate", {
        "label": "A", "delegate_name": "OnHit", "target_label": "",
    })


async def test_get_delegate_bindings(bridge):
    from unreal_mcp.tools.delegates import get_delegate_bindings
    await get_delegate_bindings(bridge, label="A", delegate_name="OnHit")
    bridge.send.assert_called_once_with("get_delegate_bindings", {
        "label": "A", "delegate_name": "OnHit",
    })


# ── Editor (new module) ──────────────────────────────────────────────────────


async def test_undo_last(bridge):
    from unreal_mcp.tools.editor import undo_last
    await undo_last(bridge)
    bridge.send.assert_called_once_with("undo_last", {})


async def test_get_selection(bridge):
    from unreal_mcp.tools.editor import get_selection
    await get_selection(bridge)
    bridge.send.assert_called_once_with("get_selection", {})


async def test_select_actor(bridge):
    from unreal_mcp.tools.editor import select_actor
    await select_actor(bridge, label="Cube", add=True)
    bridge.send.assert_called_once_with("select_actor", {
        "label": "Cube", "add": True,
    })


async def test_describe_class(bridge):
    from unreal_mcp.tools.editor import describe_class
    await describe_class(bridge, class_name="AActor")
    bridge.send.assert_called_once_with("describe_class", {"class_name": "AActor"})


async def test_get_project_path(bridge):
    from unreal_mcp.tools.editor import get_project_path
    await get_project_path(bridge)
    bridge.send.assert_called_once_with("get_project_path", {})


async def test_get_editor_mode(bridge):
    from unreal_mcp.tools.editor import get_editor_mode
    await get_editor_mode(bridge)
    bridge.send.assert_called_once_with("get_editor_mode", {})


async def test_get_project_stats(bridge):
    from unreal_mcp.tools.editor import get_project_stats
    await get_project_stats(bridge)
    bridge.send.assert_called_once_with("get_project_stats", {})


# ── Files (new module) ───────────────────────────────────────────────────────


async def test_read_file(bridge):
    from unreal_mcp.tools.files import read_file
    await read_file(bridge, path="Config/DefaultEngine.ini", max_lines=100)
    bridge.send.assert_called_once_with("read_file", {
        "path": "Config/DefaultEngine.ini", "max_lines": 100,
    })


async def test_write_file(bridge):
    from unreal_mcp.tools.files import write_file
    await write_file(bridge, path="Config/test.txt", content="hello")
    bridge.send.assert_called_once_with("write_file", {
        "path": "Config/test.txt", "content": "hello", "create_dirs": True,
    })


async def test_list_dir(bridge):
    from unreal_mcp.tools.files import list_dir
    await list_dir(bridge, path="Content", pattern="*.uasset", recursive=True)
    bridge.send.assert_called_once_with("list_dir", {
        "path": "Content", "pattern": "*.uasset", "recursive": True,
    })


async def test_search_files(bridge):
    from unreal_mcp.tools.files import search_files
    await search_files(bridge, pattern="TODO", content_search=True)
    bridge.send.assert_called_once_with("search_files", {
        "pattern": "TODO", "path": ".", "content_search": True, "max_results": 50,
    })


# ── Settings (new module) ────────────────────────────────────────────────────


async def test_get_project_setting(bridge):
    from unreal_mcp.tools.settings import get_project_setting
    await get_project_setting(bridge, section="/Script/Engine.RendererSettings", key="r.DefaultFeature.AutoExposure")
    bridge.send.assert_called_once_with("get_project_setting", {
        "section": "/Script/Engine.RendererSettings",
        "key": "r.DefaultFeature.AutoExposure",
        "config_file": "Engine",
    })


async def test_set_project_setting(bridge):
    from unreal_mcp.tools.settings import set_project_setting
    await set_project_setting(bridge, section="/Script/Engine.RendererSettings",
                              key="r.DefaultFeature.AutoExposure", value="True", config_file="Game")
    bridge.send.assert_called_once_with("set_project_setting", {
        "section": "/Script/Engine.RendererSettings",
        "key": "r.DefaultFeature.AutoExposure",
        "value": "True",
        "config_file": "Game",
    })


async def test_get_editor_pref(bridge):
    from unreal_mcp.tools.settings import get_editor_pref
    await get_editor_pref(bridge, section="ContentBrowser", key="ShowSources")
    bridge.send.assert_called_once_with("get_editor_pref", {
        "section": "ContentBrowser", "key": "ShowSources",
    })


# ── Verify (new module) ──────────────────────────────────────────────────────


@pytest.mark.parametrize("command", ["validate_references", "verify_after_change"])
@pytest.mark.parametrize("encoded", [False, True])
async def test_reference_tools(bridge, command, encoded):
    import json

    from unreal_mcp.tools import verify

    report = {"missing_refs": 1, "errors": 1, "details": [{"path": "/Game/Missing.Missing"}]}
    if command == "verify_after_change":
        report["compile"] = "idle"
    bridge.send.return_value = {"ok": True, "data": json.dumps(report) if encoded else report}
    assert await getattr(verify, command)(bridge) == report
    bridge.send.assert_awaited_once_with(command, {})


@pytest.mark.parametrize("command", ["validate_references", "verify_after_change"])
async def test_reference_tools_reject_error_envelope(bridge, command):
    from biome_mcp.errors import BiomeError

    from unreal_mcp.tools import verify

    bridge.send.return_value = {"ok": False, "err": "no editor world", "data": {"missing_refs": 0, "errors": 0}}
    with pytest.raises(BiomeError, match="no editor world"):
        await getattr(verify, command)(bridge)


async def test_scan_scene(bridge):
    from unreal_mcp.tools.verify import scan_scene
    await scan_scene(bridge)
    bridge.send.assert_called_once_with("scan_scene", {})


async def test_compile_preflight(bridge):
    from unreal_mcp.tools.verify import compile_preflight
    await compile_preflight(bridge)
    bridge.send.assert_called_once_with("compile_preflight", {})


# ── Testing (new module) ─────────────────────────────────────────────────────


async def test_run_tests(bridge):
    from unreal_mcp.tools.testing import run_tests
    await run_tests(bridge, filter="BiomeMCP", mode="editor")
    bridge.send.assert_called_once_with("run_tests", {
        "filter": "BiomeMCP", "mode": "editor",
    })


async def test_get_test_run(bridge):
    from unreal_mcp.tools.testing import get_test_run
    await get_test_run(bridge, run_id="run_123")
    bridge.send.assert_called_once_with("get_test_run", {"run_id": "run_123"})


async def test_run_tests_wait(bridge):
    from unreal_mcp.tools.testing import run_tests_wait
    await run_tests_wait(bridge, filter="Smoke", mode="game", timeout=60.0)
    bridge.send.assert_called_once_with("run_tests_wait", {
        "filter": "Smoke", "mode": "game", "timeout": 60.0,
    })


# ── Batch (new module) ───────────────────────────────────────────────────────


async def test_batch(bridge):
    from unreal_mcp.tools.batch import batch
    cmds = '[{"cmd":"ping"},{"cmd":"get_version"}]'
    await batch(bridge, commands=cmds)
    bridge.send.assert_called_once_with("batch", {"commands": cmds})


# ── Meta (new module) ────────────────────────────────────────────────────────


async def test_set_effort(bridge):
    from unreal_mcp.tools.meta import set_effort
    await set_effort(bridge, level=3)
    bridge.send.assert_called_once_with("set_effort", {"level": 3})


async def test_get_effort(bridge):
    from unreal_mcp.tools.meta import get_effort
    await get_effort(bridge)
    bridge.send.assert_called_once_with("get_effort", {})
