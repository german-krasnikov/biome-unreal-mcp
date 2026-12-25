# Unreal Biome MCP

**Place actors in an open Unreal level by script, then read their positions back.**

Experimental · Unreal Engine 5.8 · macOS build steps only · from a script, a terminal or [an MCP client such as Claude Code](#connect-an-mcp-client) · runs on your machine · free, MIT license

[![Illustration of a theatre stage with a red curtain, a microphone and a stool under one lit bulb. Tags show the positions read back from Unreal: opening mark 150,-100,120, exit mark 450,100,120 and stage light 300,0,280. Below: 3/3 staged actors verified.](docs/assets/film.svg)](docs/claude-code.md)

Illustration of a recorded run in Unreal Engine 5.8.4. Claude Code ran a prepared script for each request. The stage and its lighting are drawn. [See the requests, commands and replies](docs/claude-code.md).

**[Quick start](#quick-start)** · [Docs](https://german-krasnikov.github.io/biome-unreal-mcp/) · [Play an Unreal browser demo](https://german-krasnikov.github.io/biome-html/unreal/)

A C++ plugin inside Unreal Editor takes commands from a Python script. Its `ok` only says that Unreal took the command, so the script asks for the actor again and compares the position.

Looking for an Unreal Engine MCP server? This one [connects your AI client](#connect-an-mcp-client) to the open editor. It can create, move and copy actors, and undo the last step.

## Quick Start

### 1. See the tools, no Unreal needed

You need Git and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads Python and the packages, two of them from GitHub.

```sh
git clone https://github.com/german-krasnikov/biome-unreal-mcp.git
cd biome-unreal-mcp/server
uv sync --locked
uv run --locked uebiome list
```

The tools are grouped by their first word. The output contains these lines:

```text
ping (1)
ping  Health-check: returns 'pong' with plugin version and engine version.

Shows 107 tools. Use --ns, --effect, --grep to narrow.
```

**If `uv sync` fails**, check that you are in `server/` and that Git can reach github.com.

### 2. Place two marks and a light in Unreal

You need Unreal Engine 5.8, Xcode and `python3`, with no Python packages. The build steps are for macOS. On December 25, 2026 we ran them and the scene commands from a fresh clone, on an Apple Silicon Mac with Unreal Engine 5.8.4 and no editor window.

Stay in the bundled `uetestproject`. The demo script refuses any other project.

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

**Run the scene steps**, each one once per level. `start`, `exit` and `light` stop with an error if their actor already exists.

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

When you move an actor with `set_transform`, the plugin answers `ok`. That tells you that Unreal took the command, not where the actor stands: another actor may have the same label, or your number may be wrong. So the script asks Unreal for the actor again, and stops if the answer is wrong:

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
            return json.loads(stream.read(size))

light = "Biome_Demo_StageLight"
print(send("set_transform", label=light, location=[300, 0, 200]))
print(send("get_actor", label=light))
```

Change `9800` if your log shows another port. The first reply is only `ok`. The second one has the position to check.

To see up to 100 actors in the level, run `python3 docs/editor-probe.py get_scene_tree`.

**Check names before you send other commands.** On this port the plugin has its own names: `create_actor` here is `create_node` in the [catalog](docs/tools.md). The `CMD` lines in the [tool source](dsl/unreal-tools.biome) give the pairs, and the `ARG` lines give the arguments. The setup guide has [another example](docs/setup.md#send-commands-from-a-script).

## Connect an MCP Client

Do the quick start first. For Claude Code, run this in `server/`:

```sh
claude mcp add --scope user biome-unreal -- "$PWD/.venv/bin/uebiome" serve
```

For another client, paste the JSON that `uv run --locked uebiome configure` prints. The client gets all 107 tools. Add `--profile compact` to the arguments and it gets four: search, help, read and edit. If your log shows another port than 9800, [set it for the client](docs/setup.md#connect-an-mcp-client).

Then ask: *Add a point light called Lamp at 300,0,280, then read its position back.*

| Ask for | Tools |
|---|---|
| Read the level | `get_scene_tree`, `find_nodes`, `get_actor` |
| Create, copy, rename or delete an actor | `create_node`, `duplicate_node`, `rename_node`, `delete_node` |
| Move, turn or scale it | `set_position`, `set_rotation`, `set_scale`, `set_world_transform` |
| Add a component to it | `add_component`, `list_components` |
| Swap a material, compile a Blueprint | `assign_material`, `compile_bp` |
| Send several commands at once | `execute_batch` |
| Take back the last step | `undo` |

We ran the server with a test client and Unreal Engine 5.8.4: it created a light, moved it, read it back and undid the move. From Claude Code we tested only the connection.

## How It Works

[![A script asks the Biome plugin inside Unreal Editor to move a light to 300,0,280. The light rises and comes on. The script then reads the position back and finds 300,0,280.](docs/assets/how-it-works.svg)](docs/setup.md#architecture)

1. Your script sends one JSON command to a plugin inside Unreal Editor. The connection stays on your machine (`127.0.0.1`).
2. The plugin makes the change in the open level and answers `ok`.
3. The script asks for the same actor again and compares label, class and location. If one is wrong, it stops. The demo leaves saving to you.

An MCP client reaches the same plugin through a local Python server.

## Limits and Safety

- **Project.** Start with the bundled `uetestproject`. [Adding the plugin to your own C++ project](docs/setup.md#use-your-own-project) is untested.
- **MCP.** Some tools do less than their summary says. `play_timeline` and `stop_timeline`, for example, do nothing. [Details](docs/setup.md#current-limitations).
- **Access.** The plugin listens only on `127.0.0.1`, without a login. Any program on your machine can send commands, including console commands. The file tools can read and write outside the project folder.
- **Unsaved work.** `load_level` opens another level and drops unsaved changes in the current one.
- **Saving.** The demo never saves. `save_level`, `import_asset`, `delete_asset`, `write_file` and `set_project_setting` change files on disk.
- **Undo.** The `undo` tool reverts the editor's last step, which can be one you made by hand. We tested it after creating, moving and copying an actor, after component edits and after a batch.
- **Status.** Version 0.1.0, no packaged release.

## When Another Tool Fits Better

Choose this one if you want a small local bridge that you can read, script and change. The client side is the seven-line `send()` function above, with no packages to install. For other needs (checked December 25, 2026):

- [Epic's Unreal MCP](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor?lang=en-US): connects an AI client to the editor over MCP. It comes with Unreal Engine 5.8 and later and is also marked experimental.
- [soft-ue-cli](https://github.com/softdaddy-o/soft-ue-cli): a CLI and MCP server with releases on PyPI.
- [ue-mcp](https://github.com/db-lyon/ue-mcp): an MCP server with a setup wizard, for Unreal Engine 5.4 to 5.9.

## Documentation

| Goal | Page |
|---|---|
| Build the project, check the connection, see the limits | [Editor setup](docs/setup.md) |
| Read the recorded run, request by request | [Claude Code run](docs/claude-code.md) |
| Copy more terminal commands with their output | [Terminal gallery](docs/cli-gallery.md) |
| Look up a tool | [Tool catalog](docs/tools.md) |
| Change the code | [Maintainer guide](AI/README.md) |

## More from Biome

| Repository | What it does |
|---|---|
| [unity-biome-mcp](https://github.com/german-krasnikov/unity-biome-mcp) | Edit and playtest an open Unity project from an AI client, a terminal or a chat in the editor |
| [biome-godot-mcp](https://github.com/german-krasnikov/biome-godot-mcp) | Read and edit an open Godot .NET scene from an AI client or a terminal |
| [biome-cocos-mcp](https://github.com/german-krasnikov/biome-cocos-mcp) | Edit Cocos Creator scenes and assets from an MCP client or a terminal |
| [biome-libgdx-mcp](https://github.com/german-krasnikov/biome-libgdx-mcp) | Inspect and edit a running libGDX desktop game |
| [biome-html](https://github.com/german-krasnikov/biome-html) | Play the browser games built with these engines |
| [biome-mcp](https://github.com/german-krasnikov/biome-mcp) | The Python framework under these servers |

## License

The first-party code and documentation are licensed under the [MIT License](LICENSE).

The Unreal test project includes template files with separate Epic Games copyright notices. Those files are not covered by the MIT License.
