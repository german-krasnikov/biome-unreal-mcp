"""Run Niagara editor acceptance on the project created by prepare.py."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID

from fastmcp import Client

SUBJECT = "Biome Niagara Fixture"
NO_ASSET = "Biome Niagara No Asset"
ASSET = "/Game/BiomeNiagaraFixtureSystem.BiomeNiagaraFixtureSystem"
VALUES = [
    ("float", "BiomeFloat", "2.75", 2.75, "1.25", 1.25),
    ("int", "BiomeInt", "13", 13, "7", 7),
    ("bool", "BiomeBool", "true", True, "false", False),
    ("vec3", "BiomeVec3", "4,-5,6.5", [4, -5, 6.5], "1,2,3", [1, 2, 3]),
    ("rgba", "BiomeRGBA", "0.5,0.75,0.25,0.125", [0.5, 0.75, 0.25, 0.125],
     "0.125,0.25,0.5,1", [0.125, 0.25, 0.5, 1]),
]


def record(case: str, ok: bool, **details) -> bool:
    print(json.dumps({"case": case, "pass": ok, **details}, sort_keys=True), flush=True)
    return ok


def same_value(observed, expected) -> bool:
    if isinstance(expected, bool):
        return observed is expected
    return observed == expected


async def check_editor(project: Path, port: int) -> bool:
    from unreal_mcp import server

    bridge = server._bridge
    bridge.port = port
    snapshot_file = project / "Saved" / "niagara-snapshot.json"

    async def read_wire(name: str, args: dict) -> dict:
        deadline = time.monotonic() + 180
        while True:
            result = await bridge.send(name, args)
            if result.get("err") != "Command timed out" or time.monotonic() >= deadline:
                return result
            await bridge.close()
            await asyncio.sleep(1)

    async def console(command: str) -> None:
        reply = await bridge.send("execute_console_cmd", {"cmd": command})
        if not reply["ok"]:
            raise RuntimeError(f"Fixture console command failed: {command}: {reply}")

    async def snapshot() -> dict:
        snapshot_file.unlink(missing_ok=True)
        await console("BiomeNiagaraFixture.Snapshot")
        return json.loads(snapshot_file.read_text())

    async def call(client, tool: str, **args) -> dict:
        response = await client.call_tool(tool, args, raise_on_error=False)
        return {
            "is_error": bool(response.is_error),
            "text": "\n".join(item.text for item in response.content if hasattr(item, "text")),
            "structured": response.structured_content,
        }

    async def write(client, name: str, value: str, label: str = SUBJECT) -> dict:
        return await call(client, "set_particle_property", label=label, param=name, value=value)

    outcomes = []
    async with Client(server.mcp) as client:
        reply = await read_wire("project_path", {})
        if not reply["ok"] or Path(reply["data"]).resolve() != project:
            raise RuntimeError(f"Bridge is not connected to the disposable fixture: {reply}")
        # First loading the bundled Niagara system can exceed the bridge's 30-second
        # response deadline. The editor continues the fixture command after it times out.
        asset_file = project / "Content" / "BiomeNiagaraFixtureSystem.uasset"
        reply = await bridge.send("execute_console_cmd", {"cmd": "BiomeNiagaraFixture.Create"})
        if not reply["ok"] and reply.get("err") != "Command timed out":
            raise RuntimeError(f"Fixture creation failed: {reply}")
        deadline = time.monotonic() + 180
        while not asset_file.is_file():
            if time.monotonic() >= deadline:
                raise TimeoutError(f"The Niagara fixture did not save its asset: {reply}")
            await asyncio.sleep(1)
        initial = await snapshot()
        if (
            initial["asset"] != ASSET
            or initial["emitters"] < 1
            or initial["no_asset"] is not True
            or not asset_file.is_file()
            or not all(same_value(initial[k], expected) for k, _, _, _, _, expected in VALUES)
        ):
            raise RuntimeError(f"Fixture setup did not give the expected asset and parameters: {initial}")
        if not UUID(initial["actor_id"]).int:
            raise RuntimeError(f"The Niagara actor has an invalid GUID: {initial}")
        record("verified_component_defaults", True, native=initial)

        async def cli(*argv: str) -> tuple[int, str]:
            process = await asyncio.create_subprocess_exec(
                sys.executable, "-c", "from unreal_mcp.cli import main; main()", *argv,
                env={**os.environ, "UNREAL_MCP_PORT": str(port)},
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            )
            try:
                output, _ = await asyncio.wait_for(process.communicate(), timeout=60)
            except TimeoutError:
                process.kill()
                await process.wait()
                raise
            return process.returncode, output.decode()

        async def observed_name() -> str:
            reply = await read_wire("get_scene_tree", {
                "root_id": initial["actor_id"], "format": "json", "max_nodes": 1,
            })
            if not reply["ok"]:
                raise RuntimeError(f"Native actor tree read failed: {reply}")
            payload = reply["data"]
            objects = (json.loads(payload) if isinstance(payload, str) else payload)["objects"]
            assert len(objects) == 1 and objects[0]["id"].lower() == initial["actor_id"]
            return objects[0]["name"]

        actor_summary = await call(client, "get_actor", label=SUBJECT)
        node_details = await call(client, "describe_node", label=SUBJECT)
        old_details = await call(client, "describe_actor", label=SUBJECT)
        outcomes.append(record(
            "actor_summary_and_node_details_are_distinct",
            not actor_summary["is_error"] and not node_details["is_error"]
            and "Scale:" in actor_summary["text"] and "Comp:" not in actor_summary["text"]
            and "Hidden:" in node_details["text"] and "Comp:" in node_details["text"]
            and old_details["is_error"],
            actor_summary=actor_summary, node_details=node_details, retired=old_details,
        ))

        renamed = f"{SUBJECT} Renamed"
        rename = {"label": SUBJECT, "new_label": renamed}
        rejected = await call(client, "rename_actor", **rename)
        rejected_cli = await cli("rename_actor", f"label={SUBJECT}", f"new_label={renamed}")
        original_label = await observed_name()
        mixed = [
            {"cmd": "rename_node", "args": rename},
            {"cmd": "rename_actor", "args": {"label": renamed, "new_label": "Would be changed"}},
        ]
        batch_rejected = await call(client, "execute_batch", commands=json.dumps(mixed))
        mixed_cli = await cli("execute_batch", f"commands={json.dumps(mixed)}")
        outcomes.append(record(
            "retired_mutation_and_mixed_batches_leave_actor_unchanged",
            rejected["is_error"] and rejected_cli[0] != 0 and batch_rejected["is_error"]
            and mixed_cli[0] != 0 and original_label == SUBJECT and await observed_name() == SUBJECT,
            mcp=rejected, cli=rejected_cli, mcp_batch=batch_rejected, cli_batch=mixed_cli,
        ))

        changed = await call(client, "rename_node", **rename)
        changed_label = await observed_name()
        restored_cli = await cli("rename_node", f"label={renamed}", f"new_label={SUBJECT}")
        final_label = await observed_name()
        outcomes.append(record(
            "rename_node_mcp_write_and_cli_restore",
            not changed["is_error"] and changed_label == renamed
            and restored_cli[0] == 0 and final_label == SUBJECT,
            mcp=changed, cli=restored_cli, changed_label=changed_label, final_label=final_label,
        ))

        result = await call(client, "get_particle_system", label=SUBJECT)
        result_parameters = (result["structured"] or {}).get("parameters", {})
        outcomes.append(record(
            "read_assigned_system",
            not result["is_error"]
            and (result["structured"] or {}).get("asset") == ASSET
            and all(same_value(result_parameters.get(f"User.{name}", {}).get("value"), expected)
                    for _, name, _, _, _, expected in VALUES),
            mcp=result,
        ))

        for key, name, new, expected, original, baseline in VALUES:
            before = await snapshot()
            # Exercise both names accepted by public callers: full Niagara User prefix and bare.
            name = f"User.{name}" if key in {"float", "bool", "rgba"} else name
            target = initial["actor_id"] if key == "int" else SUBJECT
            result = await write(client, name, new, label=target)
            after = await snapshot()
            expect_snapshot = {**before, key: expected}
            lookup_name = name if name.startswith("User.") else f"User.{name}"
            readback = await call(client, "get_particle_system", label=target)
            parameters = (readback["structured"] or {}).get("parameters", {})
            outcomes.append(record(
                f"set_{key}",
                not result["is_error"] and after == expect_snapshot
                and not readback["is_error"]
                and same_value(parameters.get(lookup_name, {}).get("value"), expected),
                mcp=result, mcp_readback=readback, expected=expect_snapshot, native=after,
            ))
            restore = await write(client, name, original, label=target)
            restored = await snapshot()
            restore_snapshot = {**before, key: baseline}
            outcomes.append(record(
                f"restore_{key}", not restore["is_error"] and restored == restore_snapshot,
                mcp=restore, expected=restore_snapshot, native=restored,
            ))

        before = await snapshot()
        batch = await call(client, "execute_batch", commands=json.dumps([
            {"cmd": "set_particle_property", "args": {
                "label": initial["actor_id"], "param": "BiomeFloat", "value": "6.25",
            }},
            {"cmd": "set_particle_property", "args": {
                "label": initial["actor_id"], "param": "BiomeInt", "value": "17",
            }},
        ]))
        after = await snapshot()
        outcomes.append(record(
            "batch_updates_both_parameters",
            not batch["is_error"] and after == {**before, "float": 6.25, "int": 17},
            mcp=batch, native=after,
        ))
        undo = await call(client, "undo")
        restored = await snapshot()
        outcomes.append(record(
            "single_undo_restores_both_batch_writes",
            not undo["is_error"] and restored == before,
            mcp=undo, native=restored,
        ))

        invalid = [
            ("unknown_parameter", "User.BiomeMissing", "5"),
            ("invalid_float", "User.BiomeFloat", "not-a-number"),
            ("invalid_int", "BiomeInt", "3.5"),
            ("invalid_bool", "User.BiomeBool", "maybe"),
            ("wrong_vec3_arity", "BiomeVec3", "10,11,12,13"),
            ("wrong_rgba_arity", "User.BiomeRGBA", "1,2,3,4,5"),
        ]
        for case, name, value in invalid:
            before = await snapshot()
            result = await write(client, name, value)
            after = await snapshot()
            outcomes.append(record(
                case, result["is_error"] and before == after,
                mcp=result, unchanged=before == after, previous=before, native=after,
            ))

        missing_label = "Biome Niagara Nonexistent Actor"
        wire = await bridge.send("get_niagara", {"label": missing_label})
        if wire["ok"]:
            raise RuntimeError(f"Native negative control unexpectedly found an actor: {wire}")
        result = await call(client, "get_particle_system", label=missing_label)
        outcomes.append(record("editor_error_propagates", result["is_error"], wire=wire, mcp=result))

        for tool, args in (
            ("get_particle_system", {}),
            ("set_particle_property", {"param": "User.BiomeFloat", "value": "3"}),
            ("play_particles", {}),
            ("stop_particles", {}),
        ):
            before = await snapshot()
            result = await call(client, tool, label=NO_ASSET, **args)
            after = await snapshot()
            outcomes.append(record(
                f"no_asset_{tool}",
                result["is_error"] and after == before,
                mcp=result, unchanged=after == before,
                previous=before["no_asset_overrides"], current=after["no_asset_overrides"],
                active_before=before["no_asset_active"], active_after=after["no_asset_active"],
            ))

        final = await snapshot()
        outcomes.append(record("restored_initial_state", initial == final, initial=initial, native=final))

    record("summary", all(outcomes), passed=sum(outcomes), total=len(outcomes))
    return all(outcomes)


def run(editor: Path, project: Path, timeout: int, ddc: str | None = None) -> bool:
    config = json.loads((project / "niagara-fixture.json").read_text())
    if config.get("fixture") != "biome-niagara-acceptance":
        raise RuntimeError(f"Expected a disposable project created by prepare.py: {project}")
    port = config["port"]
    with socket.socket() as test_socket:
        test_socket.bind(("127.0.0.1", port))
    module = project / "Binaries/Mac/libUnrealEditor-uetestproject.dylib"
    slices = subprocess.check_output(["/usr/bin/lipo", "-archs", module], text=True).split()
    command = ["/usr/bin/arch", f"-{slices[0]}", editor] if len(slices) == 1 else [editor]
    log_path = project / "editor-stdout.log"
    cache = [f"-DDC={ddc}"] if ddc else []
    with log_path.open("w") as log:
        process = subprocess.Popen(
            [
                *command, project / "uetestproject.uproject", "-nullrhi", "-nosound",
                "-unattended", "-NoSplash", "-stdout", "-FullStdOutLogOutput", "-NoLiveCoding",
                "-DisablePython", f"-abslog={project / 'editor.log'}", *cache,
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + timeout
            while "(Engine Initialization) Total time:" not in log_path.read_text(errors="replace"):
                if process.poll() is not None:
                    raise RuntimeError(f"Editor exited before startup: {process.returncode} ({log_path})")
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Editor did not initialize: {log_path}")
                time.sleep(1)
            return asyncio.run(check_editor(project, port))
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--startup-timeout", type=int, default=360)
    parser.add_argument("--ddc", help="Optional Unreal derived data cache graph")
    args = parser.parse_args()
    project = args.project.resolve()
    adapter_snapshot = project / "adapter-snapshot/server/src"
    if adapter_snapshot.is_dir():
        sys.path.insert(0, str(adapter_snapshot))
    editor = args.engine.resolve() / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    raise SystemExit(0 if run(editor, project, args.startup_timeout, args.ddc) else 1)


if __name__ == "__main__":
    main()
