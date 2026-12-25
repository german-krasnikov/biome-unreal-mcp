"""Build and exercise an isolated Unreal project through the adapter and MCP server.

From server/, run:
    uv run --locked python tests/live_reference/run.py --engine "/path/to/UE_5.8"
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from biome_editor.interfaces.verify import reference_report
from biome_editor.reference_examples import check_reference_example, check_verification_example
from fastmcp import Client

from unreal_mcp import server
from unreal_mcp.adapters.verify_adapter import UnrealVerifyAdapter
from unreal_mcp.bridge import UnrealBridge

FIXTURES = Path(__file__).resolve().parent
REPO = FIXTURES.parents[2]
COMMANDS = ("validate_references", "verify_after_change")


def prepare_project(project: Path, port: int) -> Path:
    source = REPO / "uetestproject"
    for directory in ("Config", "Source"):
        shutil.copytree(source / directory, project / directory)
    (project / "Content").mkdir()
    descriptor = project / "uetestproject.uproject"
    shutil.copyfile(source / descriptor.name, descriptor)

    plugin = project / "Plugins" / "BiomeMCP"
    canonical = REPO / "unreal-plugin"
    shutil.copytree(canonical / "Source", plugin / "Source")
    shutil.copyfile(canonical / "BiomeMCP.uplugin", plugin / "BiomeMCP.uplugin")
    module = project / "Source" / "uetestproject"
    for fixture in ("ReferenceFixture.cpp", "ReferenceFixture.h", "TreeFixture.cpp", "EditFixture.cpp"):
        shutil.copyfile(FIXTURES / fixture, module / fixture)
    build_rules = module / "uetestproject.Build.cs"
    rules = build_rules.read_text()
    insertion = rules.index("PrivateDependencyModuleNames.AddRange")
    build_rules.write_text(
        rules[:insertion] + 'if (Target.bBuildEditor)\n\t\t\t'
        'PrivateDependencyModuleNames.AddRange(new string[] { "UnrealEd", "AssetRegistry" });\n\t\t'
        + rules[insertion:]
    )
    (project / "Config" / "DefaultBiomeMCP.ini").write_text(
        f"[/Script/BiomeMCP.BiomeMCPSettings]\nPort={port}\nbEnableVerify=True\nbEnableConsole=True\n"
    )
    return descriptor


async def check_editor(project: Path, port: int) -> None:
    bridge: UnrealBridge = server._bridge
    bridge.port = port
    adapter = UnrealVerifyAdapter(bridge)
    target_asset = project / "Content" / "ReferenceFixtureTarget.uasset"
    async with Client(server.mcp) as client:
        response = await bridge.send("project_path", {})
        assert response["ok"] and Path(response["data"]).resolve() == project.resolve(), response
        assert not target_asset.exists(), target_asset

        for case, setup in (
            ("live_target", "ReferenceFixture.Create"),
            ("deleted_target", "ReferenceFixture.Delete"),
        ):
            response = await bridge.send("execute_console_cmd", {"cmd": setup})
            assert response["ok"], response
            assert target_asset.is_file() == (case == "live_target"), (case, target_asset)
            for name in COMMANDS:
                report = await getattr(adapter, name)()
                print(case, name, json.dumps(report), flush=True)
                assert report["scope"] == "direct_editable_actor_soft_assets", report
                assert report["unverified_subobjects"] == int(case == "live_target"), report
                if name == "verify_after_change":
                    check_verification_example(case, report, compile_state="idle", require_missing_refs=True)
                else:
                    check_reference_example(case, report)

                wire = await bridge.send(name, {})
                assert wire["ok"] and json.loads(wire["data"]) == report, wire
                mcp_response = await client.call_tool(name, {})
                mcp_text = mcp_response.content[0].text
                check_reference_example(case, mcp_text)
                assert reference_report(mcp_text) == report, mcp_response

                if case == "deleted_target":
                    assert report["details"] == [{
                        "actor": "Reference Fixture",
                        "property": "Target",
                        "path": "/Game/ReferenceFixtureTarget.ReferenceFixtureTarget",
                    }], report
                if name == "verify_after_change":
                    assert report["compile"] == "idle", report

        response = await bridge.send("execute_console_cmd", {"cmd": "ReferenceFixture.ProbeDeletedOuter"})
        assert response["ok"], response
        for name in COMMANDS:
            report = await getattr(adapter, name)()
            assert report["missing_refs"] == report["errors"] == 2, report
            assert report["unverified_subobjects"] == 0, report
            assert any(row["path"].endswith(":NotAnExport") for row in report["details"]), report
            print("deleted_outer", name, json.dumps(report), flush=True)

        for name in ("scan_scene", "compile_preflight"):
            response = await bridge.send(name, {})
            assert response["ok"], response
            print(name, response["data"], flush=True)


    from edit_cases import check_edits
    from tree_cases import check_tree

    await check_tree(bridge, project)
    await check_edits(bridge, project)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="Unreal Engine installation on macOS")
    parser.add_argument("--startup-timeout", type=int, default=360)
    args = parser.parse_args()
    engine = args.engine.resolve() / "Engine"
    build = engine / "Build" / "BatchFiles" / "Mac" / "Build.sh"
    editor = engine / "Binaries" / "Mac" / "UnrealEditor.app" / "Contents" / "MacOS" / "UnrealEditor"

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    project = Path(tempfile.mkdtemp(prefix="biome-unreal-reference-")).resolve()
    descriptor = prepare_project(project, port)
    print(f"Fixture and logs: {project}", flush=True)

    with (project / "build.log").open("w") as log:
        subprocess.run(
            [build, "uetestprojectEditor", "Mac", "Development", f"-Project={descriptor}",
             "-WaitMutex", "-NoUBA", "-NoHotReloadFromIDE"],
            stdout=log, stderr=subprocess.STDOUT, check=True,
        )
    # Match the editor slice to the project module, even under a Rosetta Python.
    module = project / "Binaries" / "Mac" / "libUnrealEditor-uetestproject.dylib"
    architectures = subprocess.check_output(["/usr/bin/lipo", "-archs", module], text=True).split()
    editor_command = ["/usr/bin/arch", f"-{architectures[0]}", editor] if len(architectures) == 1 else [editor]
    editor_log = project / "editor-stdout.log"
    with editor_log.open("w") as log:
        process = subprocess.Popen(
            [*editor_command, descriptor, "-nullrhi", "-nosound", "-unattended", "-NoSplash", "-stdout",
             "-FullStdOutLogOutput", f"-abslog={project / 'editor.log'}"],
            stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + args.startup_timeout
            while "Engine is initialized" not in editor_log.read_text(errors="replace"):
                if process.poll() is not None:
                    raise RuntimeError(f"Unreal Editor exited with status {process.returncode}")
                if time.monotonic() >= deadline:
                    raise TimeoutError("Unreal Editor did not initialize before the startup timeout")
                time.sleep(1)
            asyncio.run(check_editor(project, port))
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    main()
