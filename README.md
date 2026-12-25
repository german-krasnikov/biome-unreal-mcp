# Unreal Biome MCP

**Place actors in an open Unreal level by script, then read their positions back.**

Experimental · Unreal Engine 5.8, bundled test project only · macOS build steps only · from a terminal or Claude Code's shell, [not from MCP clients yet](docs/setup.md#current-limitations) · runs on your machine · free, MIT license

[![Illustration of a theatre stage with a red curtain, a microphone and a stool under one lit bulb. Tags show the positions read back from Unreal: opening mark 150,-100,120, exit mark 450,100,120 and stage light 300,0,280. Below: 3/3 staged actors verified.](docs/assets/film.svg)](docs/claude-code.md)

Illustration of a recorded run in Unreal Engine 5.8.4. Claude Code ran a prepared script for each request. The stage and its lighting are drawn. [See the requests, commands and replies](docs/claude-code.md).

**[Quick start](#quick-start)** · [Docs](https://german-krasnikov.github.io/biome-unreal-mcp/) · [Play an Unreal browser demo](https://german-krasnikov.github.io/biome-html/unreal/)

A C++ plugin inside Unreal Editor takes commands from a Python script. Its `ok` does not prove that the actor moved, so the script asks for the actor again and compares the position.

Looking for an Unreal Engine MCP server? This one does not answer MCP clients yet. [See which tool fits today](#when-another-tool-fits-better).

## Quick Start

### 1. See the tools, no Unreal needed

You need Git and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads Python if it is missing.

```sh
git clone https://github.com/german-krasnikov/biome-unreal-mcp.git
cd biome-unreal-mcp/server
uv venv
uv pip install --no-deps -e .
uv run --no-sync uebiome list
```

You get 107 lines, one per tool. The editor plugin answers 57 of them today, including these two:

```text
  get_scene_tree                 [SCENE] RO
  ping                           [SYSTEM] RO
```

`RO` means read-only. `--no-deps` and `--no-sync` skip dependencies that do not resolve yet.

**If you see `Failed to spawn: uebiome`**, the install line did not run in `server/`.

### 2. Place two marks and a light in Unreal

You need Unreal Engine 5.8, Xcode and `python3`, with no Python packages. The build steps are for macOS, and we have not repeated them from a fresh clone for this page. The scene commands were recorded with Unreal Engine 5.8.4.

Stay in the bundled `uetestproject`. The demo script refuses any other project, and the plugin is [not ready for your own](#limits-and-safety).

**Build the project.** Go back to the repository root and point the variable at the folder that contains `Engine`:

```sh
cd ..
export UNREAL_ENGINE_ROOT="/path/to/UE_5.8"
"$UNREAL_ENGINE_ROOT/Engine/Build/BatchFiles/RunUBT.sh" uetestprojectEditor Mac Development \
  -Project="$(pwd -P)/uetestproject/uetestproject.uproject" -NoUBA
```

**If the shell cannot find `RunUBT.sh`**, `UNREAL_ENGINE_ROOT` points at the wrong folder.

**Open it,** then wait for `[BiomeMCP] TCP server started on 127.0.0.1:9800` in Unreal's Output Log:

```sh
open uetestproject/uetestproject.uproject
```

On Apple Silicon, see the [note in the setup guide](docs/setup.md#check-the-editor-plugin) if the editor does not load the plugin.

**Check the connection.** Create a level with **File > New Level** and do not save it. Then run this command, which prints `pong`:

```sh
python3 docs/editor-probe.py ping
```

**If you see `Connection refused`**, the editor is not open yet, or the log shows another port. Add `--port` with that number to this command and the ones below.

**Run the scene steps**, each one once per level. Creating an actor with a name that is already in use can crash the editor.

```sh
python3 docs/scene-workflow.py start
python3 docs/scene-workflow.py place
python3 docs/scene-workflow.py exit
python3 docs/scene-workflow.py light
python3 docs/scene-workflow.py review
```

`review` reads all three actors back. It should find the opening mark at `150,-100,120`, the exit mark at `450,100,120` and the light at `300,0,280`:

```text
Label:Biome_Demo_ShotStart Class:TargetPoint Loc:150.0,-100.0,120.0 Rot:0.0,45.0,-0.0 Scale:1.00,1.00,1.00
Label:Biome_Demo_ShotExit Class:TargetPoint Loc:450.0,100.0,120.0 Rot:0.0,45.0,-0.0 Scale:1.00,1.00,1.00
Label:Biome_Demo_StageLight Class:PointLight Loc:300.0,0.0,280.0 Rot:0.0,0.0,-0.0 Scale:1.00,1.00,1.00
3/3 staged actors verified. The demo did not save the level.
```

Two target points and a point light now stand in your level. The curtain and the stage are only drawn in the pictures on this page.

## “ok” Is Not a Position

When you move an actor with `set_transform`, the plugin answers `ok`. Send two coordinates instead of three, and it moves nothing and still answers `ok`. So the script asks Unreal for the actor again, and stops if the answer is wrong:

```python
def check(label, cls, position):
    result = request("get_actor", {"label": label}, read_only=True)
    loc = ",".join(f"{n:.1f}" for n in position)
    assert f"Label:{label} Class:{cls} Loc:{loc} " in result, result
    print(result)
```

The `review` step above runs this check on all three actors. It covers label, class and location. Rotation is printed for you to read. If the connection drops, the script retries a read but never an edit.

## Send Your Own Commands

Save this as `move_light.py` and run `python3 move_light.py` after the quick start. It lowers the stage light by 80 cm, then asks where the light is:

```python
import json, socket, struct

def send(cmd, **args):
    body = json.dumps({"id": "1", "cmd": cmd, "args": args}).encode()
    with socket.create_connection(("127.0.0.1", 9800), timeout=5) as conn:
        conn.sendall(struct.pack(">I", len(body)) + body)
        with conn.makefile("rb") as stream:
            size = struct.unpack(">I", stream.read(4))[0]
            return json.loads(stream.read(size), strict=False)

light = "Biome_Demo_StageLight"
print(send("set_transform", label=light, location=[300, 0, 200]))
print(send("get_actor", label=light))
```

Change `9800` if your log shows another port. The first reply is only `ok`. The second one has the position to check. We ran this file against a stand-in server, not in Unreal.

The same function can add and turn actors, as in the recorded run. Commands that swap materials and compile Blueprints are in the plugin's source and have not been tested for this page. To see up to 100 actors in the level, run `python3 docs/editor-probe.py get_scene_tree`.

**Check argument names before you call other commands.** Some differ between the [catalog](docs/tools.md) and the [plugin source](uetestproject/Plugins/BiomeMCP/Source/BiomeMCP/Private/Commands). `set_position` and `set_scale` take `x`, `y`, `z`, and `set_rotation` takes `pitch`, `yaw`, `roll`. These three use 0 for a missing value and still answer `ok`.

<details>
<summary>More lines to try</summary>

Replace the last three lines of the file with one of these groups:

```python
# Add an actor, then turn it.
# A name already in use can crash the editor.
print(send("create_actor", label="Mark",
           class_name="TargetPoint"))
print(send("set_transform", label="Mark",
           rotation=[0, 45, 0]))

# Swap a material.
print(send("assign_material", label="Door",
           material="/Game/M_Red"))

# Set a Blueprint default, then compile.
print(send("set_bp_variable",
           path="/Game/BP_Door",
           variable="OpenAngle", value="90"))
print(send("compile_bp", path="/Game/BP_Door"))
```

`Door`, `M_Red` and `BP_Door` are placeholders.

</details>

## How It Works

[![A script asks the Biome plugin inside Unreal Editor to move a light to 300,0,280. The light rises and comes on. The script then reads the position back and finds 300,0,280.](docs/assets/how-it-works.svg)](docs/setup.md#architecture)

1. Your script sends one JSON command to a plugin inside Unreal Editor. The connection stays on your machine (`127.0.0.1`).
2. The plugin makes the change in the open level and answers `ok`.
3. The script asks for the same actor again and compares label, class and location. If one is wrong, it stops. The demo leaves saving to you.

## Limits and Safety

- **Project.** Use the bundled `uetestproject`. The standalone plugin folder [is missing a header](docs/setup.md#check-the-editor-plugin), so it is not ready for your own project.
- **MCP.** The quick start does not install the server. Installed by hand, it lists the tools but cannot run them. [Details](docs/setup.md#current-limitations).
- **Access.** The plugin listens only on `127.0.0.1`, without a login. Any program on your machine can send commands, including console commands.
- **Unsaved work.** `load_level` opens another level without saving the current one, although the catalog says it saves first.
- **Saving.** The demo never saves. The `save_level` and `import_asset` commands do write to disk.
- **Undo.** The plugin marks actor and transform edits for Unreal's Undo, but we have not tested undoing one. The `undo_last` tool is not connected.
- **Status.** Version 0.1.0, no packaged release. Python CI fails on `master` (checked December 25, 2026).

## When Another Tool Fits Better

Choose this one if you want a small local bridge that you can read, script and change. The client side is the seven-line `send()` function above, with no packages to install. For other needs (checked December 25, 2026):

- [Epic's Unreal MCP](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor?lang=en-US): connects an AI client to the editor over MCP today. It comes with Unreal Engine 5.8 and later and is also marked experimental.
- [soft-ue-cli](https://github.com/softdaddy-o/soft-ue-cli): a CLI and MCP server with releases on PyPI.
- [ue-mcp](https://github.com/db-lyon/ue-mcp): an MCP server with a setup wizard, for Unreal Engine 5.4 to 5.9.

## Documentation

| Goal | Page |
|---|---|
| Build the project and check the connection | [Editor setup](docs/setup.md) |
| Read the recorded run, request by request | [Claude Code run](docs/claude-code.md) |
| Copy more terminal commands with their output | [Terminal gallery](docs/cli-gallery.md) |
| Look up a tool | [Tool catalog](docs/tools.md) |
| Change the code | [Maintainer guide](AI/README.md) |

## More from Biome

| Repository | What it does |
|---|---|
| [unity-biome-mcp](https://github.com/german-krasnikov/unity-biome-mcp) | Edit and playtest an open Unity project from an AI client, a terminal or a chat in the editor |
| [biome-godot-mcp](https://github.com/german-krasnikov/biome-godot-mcp) | Inspect and edit an open Godot .NET scene from a terminal |
| [biome-cocos-mcp](https://github.com/german-krasnikov/biome-cocos-mcp) | Edit Cocos Creator scenes and assets from an MCP client or a terminal |
| [biome-libgdx-mcp](https://github.com/german-krasnikov/biome-libgdx-mcp) | Inspect and edit a running libGDX desktop game |
| [biome-html](https://github.com/german-krasnikov/biome-html) | Play the browser games built with these engines |
| [biome-mcp](https://github.com/german-krasnikov/biome-mcp) | The Python framework under these servers |

## License

The first-party code and documentation are licensed under the [MIT License](LICENSE).

The Unreal test project includes template files with separate Epic Games copyright notices. Those files are not covered by the MIT License.
