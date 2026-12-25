"""Check that actor and component edits do what they report, against a scene dump the plugin does not write."""

import json
from pathlib import Path

from fastmcp import Client

from unreal_mcp import server


async def check_edits(bridge, project: Path) -> None:
    failures: list[str] = []
    passed = 0

    def check(name: str, condition: bool, detail: object = "") -> None:
        nonlocal passed
        print("edit", "ok  " if condition else "FAIL", name, "" if condition else detail, flush=True)
        if condition:
            passed += 1
        else:
            failures.append(name)

    async def console(cmd: str) -> None:
        response = await bridge.send("execute_console_cmd", {"cmd": cmd})
        assert response["ok"], response

    async def scene() -> dict[str, list[dict]]:
        await console("EditFixture.Dump")
        actors: dict[str, list[dict]] = {}
        for line in (project / "Saved/edit-fixture.jsonl").read_text(encoding="utf-8-sig").splitlines():
            row = json.loads(line)
            # Unreal adds and numbers the icons that the editor draws.
            row["components"] = [c for c in row["components"] if c["class"] != "BillboardComponent"]
            actors.setdefault(row["label"], []).append(row)
        return actors

    async def actor(label: str) -> dict:
        rows = (await scene()).get(label, [])
        return rows[0] if len(rows) == 1 else {"found": len(rows)}

    def parts(row: dict) -> list[tuple]:
        """Component names, classes, parents and distances from the actor, comparable between two actors."""
        return sorted(
            (
                c["name"],
                c["class"],
                c["parent"].replace(row["label"] + ".", "own."),
                [round(a - b, 2) + 0 for a, b in zip(c["location"], row["location"], strict=True)],
            )
            for c in row.get("components", [])
        )

    def at(row: dict, **expected: tuple[float, float, float]) -> bool:
        return all(
            key in row and all(abs(got - want) < 0.01 for got, want in zip(row[key], values, strict=True))
            for key, values in expected.items()
        )

    async with Client(server.mcp) as client:

        async def call(name: str, **args) -> tuple[bool, str]:
            result = await client.call_tool(name, args, raise_on_error=False)
            return not result.is_error, result.content[0].text

        async def refused(name: str, tool: str, words: str, **args) -> None:
            before = await scene()
            ok, text = await call(tool, **args)
            check(name, not ok and words in text and await scene() == before, (ok, text))

        async def undone(name: str, before: dict) -> None:
            ok, text = await call("undo")
            after = await scene()
            changed = {
                label: (before.get(label), after.get(label))
                for label in before.keys() | after.keys()
                if before.get(label) != after.get(label)
            }
            check(name, ok and not changed, (text, changed))

        await console("EditFixture.Create")

        # create_node
        empty = await scene()
        ok, text = await call("create_node", actor_class="PointLight", label="Edit_Light", location="100, 50,25.5")
        row = await actor("Edit_Light")
        check(
            "create_node uses class and location",
            ok and text == "Edit_Light" and row.get("class") == "PointLight" and at(row, location=(100, 50, 25.5)),
            (text, row),
        )
        await undone("undo removes the created actor", empty)
        ok, text = await call("create_node", actor_class="Actor", label="Edit_Empty", location="7,8,9")
        check("create_node places a plain Actor", ok and at(await actor("Edit_Empty"), location=(7, 8, 9)), text)
        await call("set_position", label="Edit_Empty", location="1,2,3")
        check(
            "a plain Actor can be moved", at(await actor("Edit_Empty"), location=(1, 2, 3)), await actor("Edit_Empty")
        )
        labels = [(await call("create_node", actor_class="PointLight"))[1] for _ in range(2)]
        found = [(await call("get_actor", label=label))[1] for label in labels if label]
        check(
            "create_node without a label returns two usable labels",
            len(set(labels)) == 2 and len(found) == 2 and all("Class:PointLight" in text for text in found),
            (labels, found),
        )
        ok, text = await call(
            "create_node", actor_class="EditFixtureBlueprint_C", label="Edit_Blueprint", location="11,12,13"
        )
        row = await actor("Edit_Blueprint")
        check(
            "create_node places a Blueprint actor",
            ok and at(row, location=(11, 12, 13)) and any(c["name"] == "Glow" for c in row["components"]),
            (text, row),
        )
        await refused(
            "create_node refuses an unknown class",
            "create_node",
            "NoSuchClass",
            actor_class="NoSuchClass",
            label="Edit_Unknown",
        )
        await refused(
            "create_node refuses an abstract class", "create_node", "Light", actor_class="Light", label="Edit_Abstract"
        )
        await refused(
            "create_node refuses two coordinates",
            "create_node",
            "location",
            actor_class="PointLight",
            label="Edit_Two",
            location="1,2",
        )

        for label in ("None", "x" * 1100):
            await refused(
                f"create_node refuses the label {label[:4]!r}",
                "create_node",
                "label",
                actor_class="PointLight",
                label=label,
            )

        # set_position, set_rotation, set_scale
        await call("create_node", actor_class="PointLight", label="Edit_Move")
        start = await scene()
        for tool, key, text_value, values in (
            ("set_position", "location", "10,-20.5,30", (10, -20.5, 30)),
            ("set_rotation", "rotation", "0,90,0", (0, 90, 0)),
            ("set_scale", "scale", "2,3,4", (2, 3, 4)),
        ):
            ok, text = await call(tool, label="Edit_Move", **{key: text_value})
            row = await actor("Edit_Move")
            check(f"{tool} sets the value", ok and at(row, **{key: values}), (text, row))
            for bad in (
                "1,2",
                "1,2,3,4",
                "1,two,3",
                "",
                "nan,0,0",
                "f,f,f",
                "X=1,Y=two,Z=3",
                "1 0,0,0",
                "-,0,0",
                "true,0,0",
            ):
                await refused(f"{tool} refuses {bad!r}", tool, key, label="Edit_Move", **{key: bad})
        for _ in range(3):
            await call("undo")
        check("three undos restore the start", await scene() == start, await actor("Edit_Move"))

        # set_world_transform
        ok, text = await call(
            "set_world_transform", label="Edit_Move", location="1,2,3", rotation="0,45,0", scale="2,2,2"
        )
        row = await actor("Edit_Move")
        check(
            "set_world_transform sets all three",
            ok and at(row, location=(1, 2, 3), rotation=(0, 45, 0), scale=(2, 2, 2)),
            (text, row),
        )
        ok, text = await call("set_world_transform", label="Edit_Move", rotation="0,10,0")
        row = await actor("Edit_Move")
        check(
            "set_world_transform keeps what is not given",
            ok and at(row, location=(1, 2, 3), rotation=(0, 10, 0), scale=(2, 2, 2)),
            (text, row),
        )
        await refused(
            "set_world_transform changes nothing if one value is wrong",
            "set_world_transform",
            "scale",
            label="Edit_Move",
            location="9,9,9",
            scale="2,2",
        )
        await refused("set_world_transform needs a value", "set_world_transform", "location", label="Edit_Move")

        ok, text = await call(
            "set_world_transform", label="Edit_Child", location="1,2,3", rotation="0,15,0", scale="2,2,2"
        )
        row = await actor("Edit_Child")
        check(
            "set_world_transform uses world space for an attached actor",
            ok
            and row.get("parent") == "Edit_Parent"
            and at(row, location=(1, 2, 3), rotation=(0, 15, 0), scale=(2, 2, 2)),
            (text, row),
        )
        await call("undo")

        # The same commands from a script on the port
        response = await bridge.send("create_actor", {"class_name": "TargetPoint", "label": "Edit_Script"})
        row = await actor("Edit_Script")
        check(
            "script: create_actor",
            response["ok"] and row.get("class") == "TargetPoint" and at(row, location=(0, 0, 0)),
            (response, row),
        )
        for cmd, args, key, values in (
            ("set_transform", {"location": [4, 5, 6]}, "location", (4, 5, 6)),
            ("set_position", {"x": 7, "y": 8, "z": 9}, "location", (7, 8, 9)),
            ("set_rotation", {"pitch": 0, "yaw": 20, "roll": 0}, "rotation", (0, 20, 0)),
            ("set_scale", {"x": 1, "y": 2, "z": 1}, "scale", (1, 2, 1)),
        ):
            response = await bridge.send(cmd, {"label": "Edit_Move", **args})
            row = await actor("Edit_Move")
            check(f"script: {cmd} {args}", response["ok"] and at(row, **{key: values}), (response, row))
        for cmd, args in (("set_transform", {"location": [1, 2]}), ("set_position", {"x": 1}), ("set_scale", {})):
            before = await scene()
            response = await bridge.send(cmd, {"label": "Edit_Move", **args})
            check(f"script: {cmd} refuses {args}", not response["ok"] and await scene() == before, response)

        # duplicate_node
        before = await scene()
        source = before["Edit_Source"][0]
        ok, text = await call("duplicate_node", label="Edit_Source", new_label="Edit_Copy", offset="0,0,100")
        copy = await actor("Edit_Copy")
        check(
            "duplicate_node keeps rotation and scale",
            ok and at(copy, location=(100, 0, 100), rotation=(0, 45, 0), scale=(2, 2, 2)),
            (text, copy),
        )
        check(
            "duplicate_node copies the components",
            len(parts(source)) > 1 and parts(copy) == parts(source),
            (parts(source), parts(copy)),
        )
        await undone("undo removes the copy", before)
        ok, text = await call("duplicate_node", label="Edit_Child", new_label="Edit_ChildCopy", offset="10,0,0")
        copy = await actor("Edit_ChildCopy")
        check(
            "duplicate_node copies an attached actor",
            ok and at(copy, location=(60, 600, 20), rotation=(0, 30, 0), scale=(1.5, 1.5, 1.5)),
            (text, copy),
        )
        check("the copy keeps the parent", copy.get("parent") == "Edit_Parent", copy)
        await call("set_world_transform", label="Edit_Blueprint", rotation="0,45,0", scale="2,2,2")
        ok, text = await call("duplicate_node", label="Edit_Blueprint", new_label="Edit_BlueprintCopy", offset="1,0,0")
        copy = await actor("Edit_BlueprintCopy")
        check(
            "duplicate_node copies a Blueprint actor",
            ok
            and at(copy, location=(12, 12, 13), rotation=(0, 45, 0), scale=(2, 2, 2))
            and parts(copy) == parts(await actor("Edit_Blueprint")),
            (text, copy),
        )
        replies = [(await call("duplicate_node", label="Edit_Source"))[1] for _ in range(2)]
        copies = [await actor(reply.partition(":")[2]) for reply in replies]
        check(
            "duplicate_node gives each copy its own label",
            len(set(replies)) == 2 and all(at(copy, location=(100, 0, 100)) for copy in copies),
            (replies, copies),
        )
        await refused(
            "duplicate_node refuses a bad offset", "duplicate_node", "offset", label="Edit_Source", offset="5"
        )
        await refused(
            "duplicate_node refuses a label in use",
            "duplicate_node",
            "Edit_Move",
            label="Edit_Source",
            new_label="Edit_Move",
        )

        await refused(
            "duplicate_node sees a label in use behind a space",
            "duplicate_node",
            "Edit_Move",
            label="Edit_Source",
            new_label="Edit_Move ",
        )
        await refused(
            "rename_node refuses a label that Unreal drops", "rename_node", "label", label="Edit_Move", new_label="None"
        )

        # add_component, get_component, remove_component
        before = await scene()
        await call("set_position", label="Edit_Move", location="300,0,0")
        ok, text = await call(
            "add_component", label="Edit_Move", component_class="PointLightComponent", comp_name="Bulb"
        )
        bulb = next((c for c in (await actor("Edit_Move")).get("components", []) if c["name"] == "Bulb"), {})
        check(
            "add_component adds a named component on the actor",
            ok
            and text == "Bulb"
            and bulb.get("class") == "PointLightComponent"
            and bool(bulb.get("parent"))
            and at(bulb, location=(300, 0, 0)),
            (text, bulb),
        )
        ok, text = await call("get_component", label="Edit_Move", comp_name="Bulb")
        check("get_component reads it", ok and "Intensity:" in text, text[:200])
        await refused(
            "add_component refuses a name in use",
            "add_component",
            "Bulb",
            label="Edit_Move",
            component_class="PointLightComponent",
            comp_name="Bulb",
        )
        await refused(
            "add_component refuses an abstract class",
            "add_component",
            "LightComponent",
            label="Edit_Move",
            component_class="LightComponent",
        )
        with_bulb = await scene()
        ok, text = await call("remove_component", label="Edit_Move", comp_name="Bulb")
        names = [c["name"] for c in (await actor("Edit_Move")).get("components", [])]
        check("remove_component removes it", ok and names and "Bulb" not in names, (text, names))
        await refused(
            "add_component refuses the name of a removed component",
            "add_component",
            "another name",
            label="Edit_Move",
            component_class="PointLightComponent",
            comp_name="Bulb",
        )
        await undone("undo restores the component", with_bulb)
        await call("undo")
        await undone("undo removes the added component", before)

        # Unreal does not attach a static component to a movable parent.
        for component_class in ("SphereReflectionCaptureComponent", "SplineMeshComponent"):
            ok, text = await call("add_component", label="Edit_Move", component_class=component_class)
            row = await actor("Edit_Move")
            added = next((c for c in row["components"] if c["name"] == text), {})
            check(
                f"add_component attaches a {component_class}",
                ok and bool(added.get("parent")) and at(added, location=tuple(row["location"])),
                (text, added),
            )
            await call("undo")
        await refused(
            "remove_component refuses a component of a Blueprint",
            "remove_component",
            "Glow",
            label="Edit_Blueprint",
            comp_name="Glow",
        )
        await refused(
            "remove_component refuses the root of a plain Actor",
            "remove_component",
            "DefaultSceneRoot",
            label="Edit_Empty",
            comp_name="DefaultSceneRoot",
        )
        response = await bridge.send(
            "add_component", {"label": "Edit_Move", "component_type": "PointLightComponent", "comp_name": "Old"}
        )
        check("script: add_component", response["ok"] and response["data"] == "Old", response)
        response = await bridge.send("get_component", {"label": "Edit_Move", "component_name": "Old"})
        check("script: get_component", response["ok"] and "Intensity:" in response["data"], response)
        response = await bridge.send("remove_component", {"label": "Edit_Move", "component_name": "Old"})
        check("script: remove_component", response["ok"], response)

        # The same tools inside a batch
        before = await scene()
        ok, text = await call(
            "execute_batch",
            commands=json.dumps(
                [
                    {
                        "cmd": "create_node",
                        "args": {"actor_class": "PointLight", "label": "Edit_Batch", "location": "1,1,1"},
                    },
                    {"cmd": "set_position", "args": {"label": "Edit_Batch", "location": "5,6,7"}},
                    {"cmd": "set_scale", "args": {"label": "Edit_Batch", "scale": "2,2,2"}},
                ]
            ),
        )
        row = await actor("Edit_Batch")
        check("execute_batch applies three edits", ok and at(row, location=(5, 6, 7), scale=(2, 2, 2)), (text, row))
        await undone("one undo reverts the batch", before)
        await console("EditFixture.Lock")
        ok, text = await call(
            "execute_batch",
            commands=json.dumps(
                [
                    {"cmd": "set_position", "args": {"label": "Edit_Move", "location": "77,0,0"}},
                    {"cmd": "duplicate_node", "args": {"label": "Edit_Move"}},
                ]
            ),
        )
        await console("EditFixture.Lock")
        check(
            "a batch keeps its good rows when a copy fails",
            not ok and "indices 1 " in text and at(await actor("Edit_Move"), location=(77, 0, 0)),
            text,
        )
        await undone("undo still reverts a batch with a failed copy", before)

        # Last: these used to stop the editor.
        await refused(
            "add_component refuses a component that needs another actor",
            "add_component",
            "LandscapeComponent",
            label="Edit_Move",
            component_class="LandscapeComponent",
        )
        await refused(
            "create_node refuses a label in use",
            "create_node",
            "Edit_Move",
            actor_class="PointLight",
            label="Edit_Move",
        )
        ok, text = await call("get_version")
        check("the editor still answers", ok, text)

    print(f"edits: {passed} checks passed, {len(failures)} failed", flush=True)
    assert not failures, failures
