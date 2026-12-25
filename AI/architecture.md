# Architecture

Short paths used below:

- `py/` = `server/src/unreal_mcp/`
- `cpp/` = `unreal-plugin/Source/BiomeMCP/Private/`

## Four routes

| Route | Path | Names | Status |
| --- | --- | --- | --- |
| Framed TCP | `docs/editor-probe.py`, `docs/scene-workflow.py` → plugin | Plugin commands | [Recorded](../docs/claude-code.md) in Unreal with an earlier plugin |
| MCP stdio (`uebiome serve`) | `py/server.py` → `py/tools/_generated_server.py` → `py/public_commands.py` → `py/bridge/` → plugin | Public tools | Works against a stand-in. [Eight tools](#where-the-catalog-and-the-plugin-disagree) have wrong arguments |
| `uebiome <tool> key=value` | `py/cli.py` → `py/public_commands.py` → `py/bridge/` → plugin | Public tools | Same |
| `uebiome list`, `describe` | `py/cli.py` → `py/tools/_generated_catalog.py` | Public tools | Offline |

`uebiome doctor` connects and sends `ping`. `uebiome configure` prints a client entry that starts `python -m unreal_mcp.server` with the current interpreter; it accepts `--tool` and ignores it. `uebiome describe` shows the summary and effect, not the arguments: `_make_provider` in `py/cli.py` passes empty schemas.

## One MCP call

1. `create_server` (`py/server.py`) builds the server with `create_engine_server` from `biome_editor`. It tries to connect at start and only logs a failure.
2. `_ValidateToolArguments` rejects unknown and missing arguments with a tool error.
3. The generated function calls `call_public_tool` (`py/public_commands.py`). `prepare_public_call` replaces the public name with `wire_command` from the catalog. For `execute_batch` it translates every row and refuses nesting. **Argument names and values pass unchanged.**
4. `UnrealBridge.send` (`py/bridge/__init__.py`) holds a lock, connects if needed and sends one frame.
5. `validate_public_response` turns `"ok": false` into a tool error. `mcp_tool_result` returns the text. `get_scene_tree` and `get_particle_system` can also return structured content.

The compact profile (`--profile compact`) registers the same tools but advertises only `discover_tools`, `tool_help`, `read_game_tool` and `edit_game_tool`, and `get_scene_tree` defaults to `json`. The server also publishes the resource `biome://catalog` and the batch guide from `py/skills.py`.

At import, `py/public_commands.py` checks the declared names against the shared vocabulary in `biome_editor`. Renaming or removing a tool that the vocabulary lists stops the package. Extra names pass, unless they are retired names such as `create_actor`.

## One request through the plugin

1. `FBiomeMCPModule::StartupModule` (`cpp/BiomeMCPModule.cpp`) reads the port setting and starts `FConnectionHandler`.
2. `FConnectionHandler::Start` (`cpp/ConnectionHandler.cpp`) binds `127.0.0.1`. An `FTcpListener` accepts clients.
3. `HandleClient` runs on one thread per client. It reads a 4-byte big-endian length, then the JSON.
4. `ping` is answered on that thread. Every other command goes into `GameThreadQueue`.
5. `FBiomeMCPModule::Tick` calls `DrainGameThreadQueue` on the game thread.
6. `CommandRouter::Dispatch` (`cpp/CommandRouter.cpp`) answers `project_path` itself and passes the rest to the generated `DispatchGenerated` (`cpp/Generated/CommandRouter.g.cpp`), which picks an `F*Commands::Handle` in `cpp/Commands/`.
7. The handler returns `JsonHelper::Ok` or `JsonHelper::Error`. The client thread writes the frame.

## Wire format

- Request: `{"id": "...", "cmd": "...", "args": {...}}`. Reply: `{"id", "ok": true, "data"}` or `{"id", "ok": false, "err"}`.
- `JsonHelper::ExtractString` finds `id` and `cmd` by text search and takes the first match. Send them before `args`.
- The plugin closes the connection on a length of 0 or above 4194304 bytes (`MaxFrameBytes`).
- `JsonHelper` serializes replies, so every frame is valid JSON. Many handlers still write a backslash and an `n` between rows, which reaches the client as those two characters: among them `get_scene_tree` in its legacy format, `find_actors`, `list_components`, `describe_actor` and `batch`. Others send real line breaks, for example `list_assets` and `get_log`. `read_file` replaces line breaks and quotes the same way, so its text is not safe to write back. Labels with quotes arrive with a backslash from `get_actor` and `describe_actor`.

## Threads and failures

- Touch `UObject` and `GEditor` on the game thread only.
- After 30 seconds without a result the client gets `Command timed out` and the connection closes. **The queued command still runs later.** Never retry a write automatically. `docs/scene-workflow.py` retries reads only.
- The bridge never repeats a command. After a transport error it drops the connection, and the next call connects again. Its connect timeout is 5 seconds and its reply timeout 300.
- If the port is busy, the plugin scans 9801 to 9899 and logs the port it took. Python does not discover it. If no port is free, there is no listener.
- The router catches `std::exception` only.
- `UnrealBridge(project_path=...)` refuses another project. No entry point sets it.

## Environment

`py/constants.py` reads `UNREAL_MCP_HOST`, `UNREAL_MCP_PORT`, `UNREAL_MCP_CONNECT_TIMEOUT` and `UNREAL_MCP_SESSION_TIMEOUT` for the bridge. The other variables in that file drive no runtime code.

## Module map

| Module | Role |
| --- | --- |
| `py/cli.py` | Entry point of `uebiome`, `unreal-biome-mcp` and `ubiome-ue`, built on `BiomeCLI` from `biome_mcp` |
| `py/server.py`, `py/skills.py` | MCP server, profiles, batch guide |
| `py/public_commands.py` | Public names → plugin commands, reply checks |
| `py/bridge/__init__.py` | TCP client, framing from `biome_mcp` |
| `py/constants.py`, `py/doctor.py` | Defaults; connection check |
| `cpp/ConnectionHandler.cpp`, `Wire.cpp`, `JsonHelper.cpp` | Sockets, framing, JSON |
| `cpp/CommandRouter.cpp`, `cpp/Generated/`, `cpp/Commands/` | Routing and 22 handler groups; `SceneTreeRead.cpp` does the bounded tree reads |
| `unreal-plugin/Source/BiomeMCP/Public/` | Headers: `JsonHelper::GetArgs`, router, connection handler, generated `ProtocolConstants.h` |
| `cpp/BiomeMCPSettings.cpp`, `BiomeMCPToolbar.cpp` | Settings panel; status in the Tools menu and the status bar; one automation test, `BiomeMCP.Editor.StatusControls` |
| `unreal-plugin/Source/BiomeMCP/BiomeMCP.Build.cs` | Engine module dependencies |

Neither the server nor the CLI uses the following. Tests cover some of it:

- The handwritten modules in `py/tools/` (`actors.py` to `viewport.py`) and `py/adapters/` (22 adapters).
- `py/bridge/_constants.py`, `command_ledger.py`, `heartbeat.py`, `send_pipeline.py`.
- The `_generated_*` modules other than catalog, server and protocol.
- `GToolRoster` (`cpp/Generated/ToolRoster.g.cpp`), which must still compile.
- `dsl/generate_settings.py`; the generator uses the copies in `dsl/generate_catalog.py`.

## Where the catalog and the plugin disagree

MCP and `uebiome` send the catalog's arguments. Scripts on the port should send the plugin's. `cpp/Commands/TransformCommands.cpp`, `ActorCommands.cpp` and `ComponentCommands.cpp` hold the first eight.

| Public tool | Plugin command | Catalog | Plugin reads | Effect of a normal MCP call |
| --- | --- | --- | --- | --- |
| `create_node` | `create_actor` | `actor_class`, `label`, `location` | `class_name`, `label` | A plain `Actor` at the origin, the reply is the label |
| `set_world_transform` | `set_transform` | three `"X,Y,Z"` strings | three arrays of three numbers | Nothing moves, reply `ok` |
| `set_position` | same | `location` | `x`, `y`, `z` | Moves to 0,0,0, reply `ok` |
| `set_rotation` | same | `rotation` | `pitch`, `yaw`, `roll` | Rotation becomes zero, reply `ok` |
| `set_scale` | same | `scale` | `x`, `y`, `z` | Scale becomes zero, reply `ok` |
| `add_component` | same | `component_class`, `comp_name` | `component_type` | Error: class `''` not found |
| `get_component`, `remove_component` | same | `comp_name` | `component_name` | Error: component not found |
| `add_track` | same | `target` | not read | Ignored |
| `create_asset` | same | `factory` | not read | Ignored |
| `play_timeline`, `stop_timeline` | `play_sequence`, `stop_sequence` | `from_time`; `path` | not read | Ignored |
| `sync_compilation` | `sync_ue` | `timeout` | not read | Ignored |
| `run_tests`, `run_tests_wait` | same | `mode`; `timeout` | not used | Ignored |

No test compares the argument names of the catalog with the handlers.

## `ok` does not prove the change

Read the value back. Besides the five tools above, these can answer success without doing the work. Names are plugin commands:

- `set_transform`, when a value is not an array of three.
- `create_actor`, when the class is unknown: it spawns a plain `Actor`.
- `duplicate_actor`, when the actor is rotated or scaled: it passes the original as the spawn template and its transform as the spawn transform, and the engine multiplies the two (`AActor::PostSpawnInitialize`, default `MultiplyWithRoot`). Only the location is set again afterwards. Read from source, for unattached actors with a native root component.
- `set_actor_property`, `set_component_property`, `set_bp_variable` and `set_anim_property`, when the value text does not parse.
- `set_material_param` with three colour components: it sets a scalar from the first.
- `get_compile_status` and `compile_preflight`: always 0 errors.
- `sync_ue` does not wait for the compile, and `no_live_coding` is also `ok`.
- `play_sequence` replies that playback is deferred; `stop_sequence` does nothing.
- `run_tests_wait` does not wait. `get_test_run` always says `state:complete`.
- `set_key` writes keys on float tracks only and replies `ok` for other types. `add_track` creates no section, and `set_key` refuses a track without one.
- `set_effort` stores a number that filters nothing. `get_editor_mode` always says `Default`.

Many catalog summaries promise more than the handler returns. Read the handler, not the summary. Examples: `screenshot` starts `HighResShot` and returns a file path and size, not a PNG; `get_scene_tree` in its legacy format is a flat list capped at depth × 100 lines; `get_world_info` returns the name, the actor count and the level count; `compile_bp` returns counts, no messages. `get_log` captures only lines written after its first use.

## Access, writes and undo

- The listener is bound to loopback and has no login. Any local process can send commands, including `execute_console_cmd`.
- `read_file` and `write_file` compare the start of a path that still contains `..`; `list_dir` and `search_files` check nothing (`cpp/Commands/FileCommands.cpp`). All four can leave the project folder.
- `load_level` calls `FEditorFileUtils::LoadMap` without saving or asking. The catalog summary says it saves first; it does not.
- Most tools address actors by label, and the first match wins. `rename_actor` and the Niagara commands also take `actor_id`, a GUID from the tree, and refuse an ambiguous label.
- `create_actor` also uses the label as the object name; `rename_actor` changes only the label, so the old name stays taken. A name already in use takes Unreal's fatal spawn path.
- `save_level` refuses a map that was never saved. `import_asset` saves what it imports. `delete_asset`, `write_file` and `set_project_setting` change the disk. `create_material`, `set_material_param`, `set_bp_variable`, `add_track` and `set_key` leave assets unsaved, and `save_level` does not save them.
- These handler files open an editor transaction: actors, transforms, component edits, material assign and parameter, Blueprint variable, and `batch` around all its rows. Level load, asset, timeline, animation, Niagara, delegate, file, settings and console commands do not. `undo_last` calls `GEditor->UndoTransaction()`, which reverts the editor's last transaction, whoever made it.
- A failed row in `batch` makes the reply an error with row indices. The other rows stay applied.

## Settings

Only the port has an effect. The security level, mutation mode, auto connect, category toggles and presets are stored but never read. Do not treat them as access control. The status shows `Connected` when any TCP client is connected.

## Extension points

A new tool needs all of these:

1. An entry in `dsl/unreal-tools.biome` with `HANDLER`, `MODULE` and `ARG` lines, and `CMD` if the plugin command has another name.
2. Regenerated files. They include the route and the handler include.
3. A handler branch in `cpp/Commands/` that reads `args` **with the same names and types** as the `ARG` lines.
4. A new engine module in `BiomeMCP.Build.cs`, if the handler needs one.
5. [The bundled copy synced](development.md#plugin-copies-and-build), a build and a probe.
6. The `107` assertions in `server/tests/test_dsl_codegen.py` and `test_public_commands.py`.
7. [The catalog table](development.md#catalog-table), `README.md`, `docs/setup.md` and this folder.

To repair the eight tools, change either the `ARG` lines or the handlers. `docs/scene-workflow.py` and the README's `send()` example rely on the current plugin arguments of `create_actor` and `set_transform`.
