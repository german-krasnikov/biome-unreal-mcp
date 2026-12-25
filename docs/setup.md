# Editor setup and development

For a no-editor first run, start with the [catalog CLI](index.md#list-tools-without-unreal-editor).

## Check the editor plugin

Use Unreal Engine 5.8 (the version declared by the test project) and the
platform's Unreal C++ build toolchain. The command below is for macOS. The
standalone health check runs with `python3` and needs no packages.

1. Use the bundled
   [`uetestproject/`](https://github.com/german-krasnikov/biome-unreal-mcp/tree/master/uetestproject).
   It has a copy of the plugin, already enabled.
2. Build the project's Editor target. On macOS, for the bundled test project
   and with `UNREAL_ENGINE_ROOT` pointing to your UE 5.8 installation:

   ```bash
   "$UNREAL_ENGINE_ROOT/Engine/Build/BatchFiles/RunUBT.sh" uetestprojectEditor Mac Development \
     -Project="$(pwd -P)/uetestproject/uetestproject.uproject" -NoUBA
   ```

3. Open the project in Unreal Editor, enable **BiomeMCP** if needed, and restart
   the editor if prompted. Look for `[BiomeMCP]` in the Output Log. The default
   TCP port is `9800`. Use the actual port from the log if the plugin picked
   another one.

   On Apple Silicon, use a native Editor when loading an arm64 build. If you
   launch a universal Editor from a Rosetta shell, prefix its executable with
   `/usr/bin/arch -arm64`. The build command above resolves the physical
   project path so macOS can find the built libraries even from a checkout
   reached through a symlink.
4. Send a framed `ping` directly to the running plugin. Change the port below
   if needed. This example uses only Python's standard library.

   ```bash
   python3 - 9800 <<'PY'
   import json
   import socket
   import struct
   import sys

   request = json.dumps({"id": "quick-check", "cmd": "ping"}).encode("utf-8")
   with socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=5) as conn:
       conn.sendall(struct.pack(">I", len(request)) + request)
       with conn.makefile("rb") as stream:
           size = struct.unpack(">I", stream.read(4))[0]
           reply = json.loads(stream.read(size))

   if not reply.get("ok") or reply.get("data") != "pong":
       raise SystemExit(f"Unexpected plugin reply: {reply}")
   print(reply["data"])
   PY
   ```

   Expected output is `pong`. This verifies the editor listener, not the MCP
   server.

   With the Python package installed, `uv run --locked uebiome doctor` in
   `server/` does the same check. It uses `UNREAL_MCP_PORT`, or 9800.

## Use your own project

Untested for this page. The project must be a C++ project for Unreal Engine 5.8.

1. Copy [`unreal-plugin/`](https://github.com/german-krasnikov/biome-unreal-mcp/tree/master/unreal-plugin)
   to `Plugins/BiomeMCP/` in your project.
2. Build the project's Editor target, open the project and enable **BiomeMCP**.
3. Send the `ping` above.

Commit or back up the project first and read the [limitations](#current-limitations).
The demo script `scene-workflow.py` refuses any project other than
`uetestproject`.

## Connect an MCP client

Install the Python package once, in `server/`:

```bash
uv sync --locked
```

For Claude Code:

```bash
claude mcp add --scope user biome-unreal -- "$PWD/.venv/bin/uebiome" serve
```

`--scope user` makes the server available in every folder. Without it Claude Code
knows the server only in the folder where you ran the command.

For other clients, `uv run --locked uebiome configure` prints an `mcpServers`
entry with absolute paths. Add `--port 9801` if the plugin took that port. With
Claude Code, add `-e UNREAL_MCP_PORT=9801` after `biome-unreal` instead.

The server starts without the editor. It connects on the first call and
reconnects after the editor restarts. A failed call is not repeated.

`uebiome serve` publishes all 107 tools. `uebiome serve --profile compact`
publishes `discover_tools`, `tool_help`, `read_game_tool` and `edit_game_tool`,
which reach the same 107.

The same tools work in the terminal, for example
`uv run --locked uebiome get_actor label=Lamp`. `uebiome help` lists the
commands; `--help` does not work without a command.

### Create and move actors

- A position, rotation or scale is one text with three numbers: `X,Y,Z`, or
  `Pitch,Yaw,Roll` for a rotation. Write `0.5`, not `.5` or `+5`. Anything else is
  refused and changes nothing.
- `create_node` takes a class name without its `A`, for example `PointLight`. A
  Blueprint needs its class name with `_C`, and Unreal must have loaded it.
- Labels must be free: `create_node` and `duplicate_node` refuse one that is in
  use. Leave the label empty and the reply contains the one Unreal chose.
- `duplicate_node` works like **Edit > Duplicate** with an offset. The copy of an
  attached actor stays attached.
- `add_component` takes a class name without its `U`, for example
  `PointLightComponent`, and attaches the component to the actor's root.

### Read large levels

`get_scene_tree` returns a flat text list unless you ask for more:

- `format=json` returns at most 50 actors with their stable ids. Set `max_nodes`
  from 1 to 1000. `format=text` and `format=summary` are shorter.
- `root_id` starts at one actor. `children_only=true` pages through its direct
  children: send the returned `next_cursor` as `cursor` with the same `root_id`.
  After a `stale_cursor` error, start again without a cursor.
- `rename_node` and the particle tools take such an id as `actor_id`. They refuse
  a label that two actors share. Other tools take the first match.

### Read and set Niagara parameters

- `get_particle_system` returns the asset, the component name and the exposed
  parameters with type and value.
- If an actor has several Niagara components, pass the name as `component`.
- `set_particle_property` takes `param`, with or without `User.`, and `value` as
  text: a float, an integer, `true` or `false`, `X,Y,Z`, or `R,G,B,A`.
- `stop_particles` stops the component at once.

### Read the checks correctly

- `validate_references` covers soft asset references that are direct, editable
  properties of level actors. It skips components, nested structures and dynamic
  arrays. `unverified_subobjects` counts paths it could not decide.
- `verify_after_change` adds whether Live Coding is compiling. It does not compile
  and does not prove that the project compiles.
- `execute_batch` continues after a failed row and then reports an error with the
  row numbers, counted from 0. The other edits stay.

## Send commands from a script

[The start page](https://github.com/german-krasnikov/biome-unreal-mcp#send-your-own-commands)
has the seven-line `send()` function. With it, this adds an actor and turns it:

```python
print(send("create_actor", label="Mark", class_name="TargetPoint"))
print(send("set_transform", label="Mark", rotation=[0, 45, 0]))
```

- The arguments are the ones in the [catalog source](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/dsl/unreal-tools.biome).
  Three numbers can be a list, as above, or a text such as `"0,45,0"`.
- Older scripts keep working: `class_name` for `actor_class`, `component_type` for
  `component_class`, `component_name` for `comp_name`, `x`, `y`, `z` in
  `set_position` and `set_scale`, and `pitch`, `yaw`, `roll` in `set_rotation`.

## Architecture

There are two routes to the C++ editor plugin, both over loopback TCP:

- A local script, such as [`scene-workflow.py`](scene-workflow.py), opens the
  connection itself. This is the [recorded route](claude-code.md).
- An MCP client or the `uebiome` command goes through the Python package.

Each UTF-8 JSON message is prefixed by a four-byte big-endian length. Socket
workers handle `ping` directly. Other commands are queued for the game thread.

Scripts use the plugin's command names, such as `create_actor`. The Python
package publishes the names in the [catalog](tools.md), such as `create_node`,
and translates them. The arguments are the same on both routes.

The plugin tries port `9800` first by default and scans for an available port
if needed. The Python bridge reads `UNREAL_MCP_HOST` (default `127.0.0.1`),
`UNREAL_MCP_PORT` (default `9800`), `UNREAL_MCP_CONNECT_TIMEOUT` (default 5
seconds) and `UNREAL_MCP_SESSION_TIMEOUT` (default 300 seconds). It does not
discover the fallback port automatically, and it does not check which project
answers.

## Current limitations

- `set_node_property` and `set_component_property` answer `ok` even if Unreal
  cannot read the value. Read it back.
- Some summaries promise more than the plugin does. `screenshot` returns the path
  of a file, not an image. `play_timeline` and `stop_timeline` do nothing.
  `get_compile_status` always reports 0 errors. `run_tests_wait` does not wait,
  and `get_test_run` always says `complete`.
- `load_level` drops unsaved changes in the current level. Save it first.
- Most tools find an actor by its label. If two actors share one, the first match
  is used.
- Any local program can use the port. There is no login. The security level and
  the tool categories in Project Settings are stored but not enforced.
- `read_file` and `write_file` accept `..` in a path, and `list_dir` and
  `search_files` do not check the path, so all four can leave the project folder.
- Many lists show the two characters `\n` where a line should break. `read_file`
  does the same and puts a backslash before quotes, so do not write its text back
  with `write_file`.
- `undo` reverts the editor's last step, whoever made it.
- Automated tests in Unreal Engine 5.8.4 cover creating, moving and copying
  actors, components, batches, undo, tree reads and the reference checks, without
  an editor window. The other tools have no such test.

## Generated sources

The catalog originates in [`dsl/unreal-tools.biome`](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/dsl/unreal-tools.biome).
The [generator](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/dsl/generate.py) needs Python, Node.js 22+ with npm, a sibling
checkout of [biome-game-engine-core-mcp](https://github.com/german-krasnikov/biome-game-engine-core-mcp)
(shared generator and constructs), and a DSL compiler that is not public.
A public checkout alone therefore cannot run the generator. The full check
requires the `TOOLCHAIN` revision declared in
[`dsl/biome.project`](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/dsl/biome.project). Maintainers build the compiler with
`npm ci && npm run build` from its `implementations/typescript` directory.
The shared core checkout must contain `dsl/product_codegen.py`. The
`CONSTRUCTS … AT` revision pins the constructs, not the checkout for the
Python generator. With those dependencies in place, run from the
Unreal repository root:

```bash
python3 dsl/generate.py --check
```

Without the compiler, `python3 dsl/check_content_lock.py` checks that the
committed sources and outputs belong together. CI runs this check. Do not edit
generated output by hand.
