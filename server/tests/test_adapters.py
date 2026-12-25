"""Dedicated adapter tests — all 22 adapters with ABC isinstance checks."""
from __future__ import annotations

import base64
from unittest.mock import AsyncMock

import pytest
from biome_editor.interfaces import (
    IAnimationSystem,
    IAssetManager,
    IBatchSystem,
    ICompileSystem,
    IConsoleLog,
    IEditorOps,
    IFilesystem,
    IMaterialSystem,
    INodeOps,
    IPlayMode,
    IProjectSettings,
    IPropertySystem,
    ISceneGraph,
    ISignalSystem,
    ITestingSystem,
    ITimelineSystem,
    ITransformSystem,
    IVerifySystem,
    IVFXSystem,
    IViewportCapture,
)


@pytest.fixture
def bridge():
    b = AsyncMock()
    b.send = AsyncMock(return_value={"ok": True, "data": "test"})
    return b


# --- SceneAdapter ---

class TestSceneAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealSceneAdapter
        a = UnrealSceneAdapter(bridge)
        assert isinstance(a, ISceneGraph)

    @pytest.mark.asyncio
    async def test_get_tree(self, bridge):
        from unreal_mcp.adapters import UnrealSceneAdapter
        a = UnrealSceneAdapter(bridge)
        await a.get_tree(depth=5)
        bridge.send.assert_called_once_with("get_scene_tree", {"depth": 5})

    @pytest.mark.asyncio
    async def test_create_node(self, bridge):
        from unreal_mcp.adapters import UnrealSceneAdapter
        a = UnrealSceneAdapter(bridge)
        await a.create_node("PointLight", "MyLight", "")
        bridge.send.assert_called_once_with("create_actor", {"class_name": "PointLight", "label": "MyLight"})

    @pytest.mark.asyncio
    async def test_delete_node(self, bridge):
        from unreal_mcp.adapters import UnrealSceneAdapter
        a = UnrealSceneAdapter(bridge)
        await a.delete_node("MyLight")
        bridge.send.assert_called_once_with("delete_actor", {"label": "MyLight"})

    @pytest.mark.asyncio
    async def test_open_scene(self, bridge):
        from unreal_mcp.adapters import UnrealSceneAdapter
        a = UnrealSceneAdapter(bridge)
        await a.open_scene("/Game/Maps/Test")
        bridge.send.assert_called_once_with("load_level", {"path": "/Game/Maps/Test"})

    @pytest.mark.asyncio
    async def test_save_scene(self, bridge):
        from unreal_mcp.adapters import UnrealSceneAdapter
        a = UnrealSceneAdapter(bridge)
        await a.save_scene()
        bridge.send.assert_called_once_with("save_level", {})


# --- TransformAdapter ---

class TestTransformAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealTransformAdapter
        assert isinstance(UnrealTransformAdapter(bridge), ITransformSystem)

    @pytest.mark.asyncio
    async def test_set_transform(self, bridge):
        from unreal_mcp.adapters import UnrealTransformAdapter
        a = UnrealTransformAdapter(bridge)
        await a.set_transform("A", position=[1, 2, 3], rotation=[0, 0, 0], scale=[1, 1, 1])


# --- MaterialAdapter ---

class TestMaterialAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealMaterialAdapter
        assert isinstance(UnrealMaterialAdapter(bridge), IMaterialSystem)

    @pytest.mark.asyncio
    async def test_create_material(self, bridge):
        from unreal_mcp.adapters import UnrealMaterialAdapter
        a = UnrealMaterialAdapter(bridge)
        await a.create_material("/Game/M_New", "M_Base")
        bridge.send.assert_called_once_with("create_material", {"path": "/Game/M_New", "parent": "M_Base"})

    @pytest.mark.asyncio
    async def test_assign_material(self, bridge):
        from unreal_mcp.adapters import UnrealMaterialAdapter
        a = UnrealMaterialAdapter(bridge)
        await a.assign_material("Cube", "/Game/M_Red", 0)


# --- AnimationAdapter ---

class TestAnimationAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealAnimationAdapter
        assert isinstance(UnrealAnimationAdapter(bridge), IAnimationSystem)

    @pytest.mark.asyncio
    async def test_play(self, bridge):
        from unreal_mcp.adapters import UnrealAnimationAdapter
        a = UnrealAnimationAdapter(bridge)
        await a.play_animation("Char", "Idle")

    @pytest.mark.asyncio
    async def test_stop(self, bridge):
        from unreal_mcp.adapters import UnrealAnimationAdapter
        a = UnrealAnimationAdapter(bridge)
        await a.stop_animation("Char")
        bridge.send.assert_called_once_with("stop_anim", {"label": "Char"})


# --- VFXAdapter ---

class TestVFXAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealVFXAdapter
        assert isinstance(UnrealVFXAdapter(bridge), IVFXSystem)

    @pytest.mark.asyncio
    async def test_play(self, bridge):
        from unreal_mcp.adapters import UnrealVFXAdapter
        a = UnrealVFXAdapter(bridge)
        await a.play_particles("FX1")
        bridge.send.assert_called_once_with("play_niagara", {"label": "FX1"})


# --- TimelineAdapter ---

class TestTimelineAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealTimelineAdapter
        assert isinstance(UnrealTimelineAdapter(bridge), ITimelineSystem)

    @pytest.mark.asyncio
    async def test_add_track(self, bridge):
        from unreal_mcp.adapters import UnrealTimelineAdapter
        a = UnrealTimelineAdapter(bridge)
        await a.add_track("/Game/Seq", "FloatTrack", "")

    @pytest.mark.asyncio
    async def test_play(self, bridge):
        from unreal_mcp.adapters import UnrealTimelineAdapter
        a = UnrealTimelineAdapter(bridge)
        await a.play_timeline("/Game/Seq")


# --- ConsoleAdapter ---

class TestConsoleAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealConsoleAdapter
        assert isinstance(UnrealConsoleAdapter(bridge), IConsoleLog)

    @pytest.mark.asyncio
    async def test_get_logs(self, bridge):
        from unreal_mcp.adapters import UnrealConsoleAdapter
        a = UnrealConsoleAdapter(bridge)
        await a.get_logs(count=20)

    @pytest.mark.asyncio
    async def test_mark_returns_uuid(self, bridge):
        from unreal_mcp.adapters import UnrealConsoleAdapter
        a = UnrealConsoleAdapter(bridge)
        result = await a.mark()
        assert isinstance(result, str)
        assert len(result) > 0


# --- ViewportAdapter ---

class TestViewportAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealViewportAdapter
        assert isinstance(UnrealViewportAdapter(bridge), IViewportCapture)

    @pytest.mark.asyncio
    async def test_screenshot_returns_bytes(self, bridge):
        b64 = base64.b64encode(b"PNG_DATA").decode()
        bridge.send.return_value = {"ok": True, "data": b64}
        from unreal_mcp.adapters import UnrealViewportAdapter
        a = UnrealViewportAdapter(bridge)
        result = await a.screenshot()
        assert isinstance(result, bytes)


# --- PlayModeAdapter ---

class TestPlayModeAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealPlayModeAdapter
        assert isinstance(UnrealPlayModeAdapter(bridge), IPlayMode)

    @pytest.mark.asyncio
    async def test_enter(self, bridge):
        from unreal_mcp.adapters import UnrealPlayModeAdapter
        a = UnrealPlayModeAdapter(bridge)
        await a.enter()
        bridge.send.assert_called_once_with("start_pie", {"simulate": False})

    @pytest.mark.asyncio
    async def test_exit(self, bridge):
        from unreal_mcp.adapters import UnrealPlayModeAdapter
        a = UnrealPlayModeAdapter(bridge)
        await a.exit()
        bridge.send.assert_called_once_with("stop_pie", {})


# --- CompileAdapter ---

class TestCompileAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealCompileAdapter
        assert isinstance(UnrealCompileAdapter(bridge), ICompileSystem)

    @pytest.mark.asyncio
    async def test_get_errors(self, bridge):
        from unreal_mcp.adapters import UnrealCompileAdapter
        a = UnrealCompileAdapter(bridge)
        await a.get_errors()
        bridge.send.assert_called_once_with("get_compile_status", {})

    @pytest.mark.asyncio
    async def test_sync(self, bridge):
        from unreal_mcp.adapters import UnrealCompileAdapter
        a = UnrealCompileAdapter(bridge)
        await a.sync(timeout=30.0)


# --- PropertyAdapter ---

class TestPropertyAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealPropertyAdapter
        assert isinstance(UnrealPropertyAdapter(bridge), IPropertySystem)

    @pytest.mark.asyncio
    async def test_get(self, bridge):
        from unreal_mcp.adapters import UnrealPropertyAdapter
        a = UnrealPropertyAdapter(bridge)
        await a.get_properties("Actor1")

    @pytest.mark.asyncio
    async def test_set(self, bridge):
        from unreal_mcp.adapters import UnrealPropertyAdapter
        a = UnrealPropertyAdapter(bridge)
        await a.set_property("Actor1", "Health", 100)


# --- NodeOpsAdapter ---

class TestNodeOpsAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealNodeOpsAdapter
        assert isinstance(UnrealNodeOpsAdapter(bridge), INodeOps)

    @pytest.mark.asyncio
    async def test_rename(self, bridge):
        from unreal_mcp.adapters import UnrealNodeOpsAdapter
        a = UnrealNodeOpsAdapter(bridge)
        await a.rename("Old", "New")

    @pytest.mark.asyncio
    async def test_reparent(self, bridge):
        from unreal_mcp.adapters import UnrealNodeOpsAdapter
        a = UnrealNodeOpsAdapter(bridge)
        await a.reparent("Child", "Parent")

    @pytest.mark.asyncio
    async def test_duplicate(self, bridge):
        from unreal_mcp.adapters import UnrealNodeOpsAdapter
        a = UnrealNodeOpsAdapter(bridge)
        await a.duplicate("Obj1", "Obj1_Copy")


# --- SignalAdapter ---

class TestSignalAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealSignalAdapter
        assert isinstance(UnrealSignalAdapter(bridge), ISignalSystem)

    @pytest.mark.asyncio
    async def test_list(self, bridge):
        from unreal_mcp.adapters import UnrealSignalAdapter
        a = UnrealSignalAdapter(bridge)
        await a.list_signals("Actor1")
        bridge.send.assert_called_once_with("list_delegates", {"label": "Actor1"})

    @pytest.mark.asyncio
    async def test_connect(self, bridge):
        from unreal_mcp.adapters import UnrealSignalAdapter
        a = UnrealSignalAdapter(bridge)
        await a.connect_signal("A", "OnDamage", "B", "HandleDamage")


# --- FilesystemAdapter ---

class TestFilesystemAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealFilesystemAdapter
        assert isinstance(UnrealFilesystemAdapter(bridge), IFilesystem)

    @pytest.mark.asyncio
    async def test_read(self, bridge):
        bridge.send.return_value = {"ok": True, "data": "content"}
        from unreal_mcp.adapters import UnrealFilesystemAdapter
        a = UnrealFilesystemAdapter(bridge)
        await a.read_file("test.txt")

    @pytest.mark.asyncio
    async def test_write(self, bridge):
        from unreal_mcp.adapters import UnrealFilesystemAdapter
        a = UnrealFilesystemAdapter(bridge)
        await a.write_file("test.txt", "hello")

    @pytest.mark.asyncio
    async def test_list_dir(self, bridge):
        from unreal_mcp.adapters import UnrealFilesystemAdapter
        a = UnrealFilesystemAdapter(bridge)
        await a.list_dir("Source")


# --- ProjectSettingsAdapter ---

class TestProjectSettingsAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealProjectSettingsAdapter
        assert isinstance(UnrealProjectSettingsAdapter(bridge), IProjectSettings)

    @pytest.mark.asyncio
    async def test_get(self, bridge):
        from unreal_mcp.adapters import UnrealProjectSettingsAdapter
        a = UnrealProjectSettingsAdapter(bridge)
        await a.get_setting("key")

    @pytest.mark.asyncio
    async def test_set(self, bridge):
        from unreal_mcp.adapters import UnrealProjectSettingsAdapter
        a = UnrealProjectSettingsAdapter(bridge)
        await a.set_setting("key", "value")


# --- EditorOpsAdapter ---

class TestEditorOpsAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealEditorOpsAdapter
        assert isinstance(UnrealEditorOpsAdapter(bridge), IEditorOps)

    @pytest.mark.asyncio
    async def test_undo(self, bridge):
        from unreal_mcp.adapters import UnrealEditorOpsAdapter
        a = UnrealEditorOpsAdapter(bridge)
        await a.undo()
        bridge.send.assert_called_once_with("undo_last", {})

    @pytest.mark.asyncio
    async def test_select_node(self, bridge):
        from unreal_mcp.adapters import UnrealEditorOpsAdapter
        a = UnrealEditorOpsAdapter(bridge)
        await a.select_node("Cube")


# --- AssetAdapter ---

class TestAssetAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealAssetAdapter
        assert isinstance(UnrealAssetAdapter(bridge), IAssetManager)

    @pytest.mark.asyncio
    async def test_list(self, bridge):
        from unreal_mcp.adapters import UnrealAssetAdapter
        a = UnrealAssetAdapter(bridge)
        await a.list_assets("/Game/")

    @pytest.mark.asyncio
    async def test_info(self, bridge):
        from unreal_mcp.adapters import UnrealAssetAdapter
        a = UnrealAssetAdapter(bridge)
        await a.get_asset_info("/Game/M_Red")


# --- BatchAdapter ---

class TestBatchAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealBatchAdapter
        assert isinstance(UnrealBatchAdapter(bridge), IBatchSystem)

    @pytest.mark.asyncio
    async def test_execute(self, bridge):
        from unreal_mcp.adapters import UnrealBatchAdapter
        a = UnrealBatchAdapter(bridge)
        await a.execute_batch([{"cmd": "ping"}])


# --- VerifyAdapter ---

class TestVerifyAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealVerifyAdapter
        assert isinstance(UnrealVerifyAdapter(bridge), IVerifySystem)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("command", ["validate_references", "verify_after_change"])
    async def test_reference_report(self, bridge, command):
        import json

        from unreal_mcp.adapters import UnrealVerifyAdapter

        report = {"missing_refs": 2, "errors": 2}
        if command == "verify_after_change":
            report["compile"] = "idle"
        bridge.send.return_value = {"ok": True, "data": json.dumps(report)}
        adapter = UnrealVerifyAdapter(bridge)
        assert await getattr(adapter, command)() == report
        bridge.send.assert_awaited_once_with(command, {})

    @pytest.mark.asyncio
    async def test_scan_scene(self, bridge):
        from unreal_mcp.adapters import UnrealVerifyAdapter
        a = UnrealVerifyAdapter(bridge)
        await a.scan_scene()


# --- TestingAdapter ---

class TestTestingAdapter:
    def test_isinstance(self, bridge):
        from unreal_mcp.adapters import UnrealTestingAdapter
        assert isinstance(UnrealTestingAdapter(bridge), ITestingSystem)

    @pytest.mark.asyncio
    async def test_run(self, bridge):
        from unreal_mcp.adapters import UnrealTestingAdapter
        a = UnrealTestingAdapter(bridge)
        await a.run_tests(filter="Biome")

    @pytest.mark.asyncio
    async def test_get_run(self, bridge):
        from unreal_mcp.adapters import UnrealTestingAdapter
        a = UnrealTestingAdapter(bridge)
        await a.get_test_run("run123")


# --- ActorAdapter and ComponentAdapter (no core ABC, standalone) ---

class TestActorAdapter:
    @pytest.mark.asyncio
    async def test_instantiation(self, bridge):
        from unreal_mcp.adapters import UnrealActorAdapter
        a = UnrealActorAdapter(bridge)
        assert a is not None

class TestComponentAdapter:
    @pytest.mark.asyncio
    async def test_instantiation(self, bridge):
        from unreal_mcp.adapters import UnrealComponentAdapter
        a = UnrealComponentAdapter(bridge)
        assert a is not None
