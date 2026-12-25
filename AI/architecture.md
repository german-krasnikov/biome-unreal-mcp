# Architecture

Short paths used below:

- `py/` = `server/src/unreal_mcp/`
- `cpp/` = `unreal-plugin/Source/BiomeMCP/Private/`

## Four paths

| Path | Route | Status |
| --- | --- | --- |
| `uebiome list` | `py/cli.py` → `py/tools/_generated_catalog.py` | Works offline, without dependencies |
| Framed TCP | `docs/editor-probe.py`, `docs/scene-workflow.py` → plugin | Works. This is the [recorded route](../docs/claude-code.md) |
| `uebiome call` | `py/cli.py` → `py/bridge/` → plugin | Arguments are lost, so only commands that need none work |
| MCP stdio (`uebiome serve`) | `py/server.py` → `_generated_server.register_all` → `py/bridge/` | Lists 107 tools. Every call raises "not connected" |

Why the last two fail:

- `UnrealBridge._raw_send` (`py/bridge/__init__.py`) builds `{"id", "cmd", **args}`. Handlers read `args`, and a missing object counts as empty. `get_scene_tree` then reads depth 0 and returns nothing.
- An argument named `cmd`, as in `execute_console_cmd`, replaces the command name.
- Passing `--args '{"args": {...}}'` to `uebiome call` produces the right frame. Use it for diagnosis only.
- `py/server.py` creates a bridge and never calls `connect()`.

Other CLI commands: `uebiome doctor` calls a missing `doctor.run_checks()`. `uebiome configure` prints a `uvx` configuration for a package that is not published. `python -m unreal_mcp.cli` does nothing, because the module has no `__main__` guard. `call`, `doctor` and `serve` need the `biome-mcp` package.

## One request through the plugin

1. `FBiomeMCPModule::StartupModule` (`cpp/BiomeMCPModule.cpp`) reads the port setting and starts `FConnectionHandler`.
2. `FConnectionHandler::Start` (`cpp/ConnectionHandler.cpp`) binds `127.0.0.1`. An `FTcpListener` accepts clients.
3. `HandleClient` runs on one thread per client. It reads a 4-byte big-endian length, then the JSON.
4. `ping` is answered on that thread. Every other command goes into `GameThreadQueue`.
5. `FBiomeMCPModule::Tick` calls `DrainGameThreadQueue` on the game thread.
6. `CommandRouter::Dispatch` (`cpp/CommandRouter.cpp`) picks an `F*Commands::Handle` in `cpp/Commands/`.
7. The handler returns `JsonHelper::Ok` or `JsonHelper::Error`. The client thread writes the frame.

## Wire format

- Request: `{"id": "...", "cmd": "...", "args": {...}}`. Reply: `{"id", "ok": true, "data"}` or `{"id", "ok": false, "err"}`.
- `JsonHelper::ExtractString` finds `id` and `cmd` by text search and takes the first match. Send them before `args`.
- The plugin closes the connection on a length of 0 or above 4194304 bytes (`MaxFrameBytes`).

## Threads and failures

- Touch `UObject` and `GEditor` on the game thread only.
- After 30 seconds without a result the client gets `Command timed out` and the connection closes. **The queued command still runs later.** Never retry a write automatically. `docs/scene-workflow.py` retries reads only.
- If the port is busy, the plugin scans 9801 to 9899 and logs the port it took. Python does not discover it. If no port is free, there is no listener.
- The router catches `std::exception` only.
- The bridge has a connect timeout, no read timeout and no automatic reconnect.
- `UnrealBridge(project_path=...)` refuses another project. No entry point sets it.

## Environment

`py/constants.py` reads `UNREAL_MCP_HOST`, `UNREAL_MCP_PORT` and `UNREAL_MCP_CONNECT_TIMEOUT` for the bridge. `uebiome call --port` defaults to 9800 and ignores `UNREAL_MCP_PORT`. The other variables in that file drive no runtime code.

## Module map

| Module | Role |
| --- | --- |
| `py/cli.py` | Entry point of `uebiome`, `unreal-biome-mcp` and `ubiome-ue` |
| `py/server.py` | MCP server and generated registration |
| `py/bridge/__init__.py` | TCP client, framing from `biome_mcp` |
| `py/constants.py`, `py/doctor.py` | Defaults; TCP connection check (`python -m unreal_mcp.doctor`) |
| `cpp/ConnectionHandler.cpp`, `Wire.cpp`, `JsonHelper.cpp` | Sockets, framing, JSON |
| `cpp/CommandRouter.cpp`, `cpp/Commands/` | Routing and 22 handler groups |
| `unreal-plugin/Source/BiomeMCP/Public/` | Headers: `JsonHelper::GetArgs`, router, connection handler, generated `ProtocolConstants.h` |
| `cpp/BiomeMCPSettings.cpp`, `BiomeMCPToolbar.cpp` | Settings panel and toolbar label |
| `cpp/Generated/` | `CommandRouter::DispatchGenerated` (all 107 names) and the tool roster |
| `unreal-plugin/Source/BiomeMCP/BiomeMCP.Build.cs` | Engine module dependencies |

No runtime path uses the following. Changing them does not change behaviour:

- `register_all` in `py/tools/__init__.py` (57 handwritten wrappers) and the handwritten modules beside it.
- `py/adapters/` (22 adapters; the package needs `biome_editor`).
- `py/bridge/_constants.py`, `command_ledger.py`, `heartbeat.py`, `send_pipeline.py`.
- `py/tools/catalog_params.py` and the `_generated_*` modules other than catalog, server and protocol.
- `GToolRoster` (`cpp/Generated/ToolRoster.g.cpp`), read by nothing, and `DispatchGenerated`, reached only through the unrouted `batch`. Both must still compile.

## Tools the plugin does not answer

`DispatchGenerated` is called only by the `batch` handler, and `batch` is not routed. So these 50 names return `Unknown command`, although all have handler code:

| Category | Unrouted |
| --- | --- |
| SCENE (3 of 7) | `find_actors`, `scene_diff`, `fingerprint` |
| ACTORS (6 of 11) | `duplicate_actor`, `reparent_actor`, `describe_actor`, `set_actor_hidden`, `get_actor_properties`, `inspect` |
| TRANSFORM (1 of 6) | `get_spatial_context` |
| COMPONENTS (1 of 5) | `set_component_property` |
| TIMELINE (1 of 7) | `remove_track` |
| VIEWPORT (1 of 4) | `screenshot_game` |
| CONSOLE (3 of 5) | `console_mark`, `get_console_since`, `console_clear` |
| PLAY (1 of 4) | `get_play_state` |
| ASSETS (3 of 6) | `create_asset`, `delete_asset`, `rescan_assets` |
| SYSTEM (2 of 6) | `get_capabilities`, `doctor` |
| DELEGATES (all 4) | `list_delegates`, `bind_delegate`, `unbind_delegate`, `get_delegate_bindings` |
| EDITOR (all 7) | `undo_last`, `get_selection`, `select_actor`, `describe_class`, `get_project_path`, `get_editor_mode`, `get_project_stats` |
| FILES (all 4) | `read_file`, `write_file`, `list_dir`, `search_files` |
| SETTINGS (all 3) | `get_project_setting`, `set_project_setting`, `get_editor_pref` |
| VERIFY (all 4) | `validate_references`, `scan_scene`, `verify_after_change`, `compile_preflight` |
| TESTING (all 3) | `run_tests`, `get_test_run`, `run_tests_wait` |
| BATCH (1) | `batch` |
| META (all 2) | `set_effort`, `get_effort` |

`project_path` is routed but not in the catalog. [Recompute the counts](development.md#recompute-the-routing-counts).

## Where the catalog and the plugin disagree

For routed tools. Send the plugin's names. The handwritten wrappers in `py/tools/` mostly match the plugin; the generated server and catalog follow the DSL.

| Tool | Catalog | Plugin reads | Effect of following the catalog |
| --- | --- | --- | --- |
| `create_actor` | `actor_class`, `label`, `location` | `class_name`, `label` | A plain `Actor` at the origin, reply `ok` |
| `set_transform` | three `"X,Y,Z"` strings | three arrays of three numbers | Nothing moves, reply `ok` |
| `set_position` | `location` | `x`, `y`, `z` | Moves to 0,0,0 |
| `set_rotation` | `rotation` | `pitch`, `yaw`, `roll` | Rotation becomes zero |
| `set_scale` | `scale` | `x`, `y`, `z` | Scale becomes zero |
| `add_component` | `component_class`, `comp_name` | `component_type` | Error: class `''` not found |
| `get_component`, `remove_component` | `comp_name` | `component_name` | The component is not found |
| `get_component` | `compress` | not read | Ignored |
| `add_track` | `target` | not read | Ignored |
| `play_sequence` | `from_time` | not read | Ignored |
| `stop_sequence` | `path` | not read | Ignored |
| `sync_ue` | `timeout` | not read | Ignored |

The generated server also passes the DSL symbols `GLOB_ALL`, `ORIGIN` and `OFFSET_UP` as literal default strings.

## `ok` does not prove the change

Read the value back. These routed commands can answer success without doing the work:

- `set_transform`, when a value is not an array of three.
- `create_actor`, when the class is unknown: it spawns a plain `Actor` (`cpp/Commands/ActorCommands.cpp`).
- `set_actor_property`, `set_bp_variable` and `set_anim_property`, when the value text does not parse.
- `set_material_param` with three colour components: it sets a scalar from the first.
- `get_compile_status`: always `errors:0 warnings:0 state:idle`.
- `sync_ue` does not wait for the compile, and `no_live_coding` is also `ok`.
- `play_sequence` replies that playback is deferred; `stop_sequence` does nothing.
- `set_key` writes keys on float tracks only and replies `ok` for other types. `add_track` creates no section, and `set_key` refuses a track without one.

Unrouted stubs to fix before routing them: `compile_preflight` (constant `errors:0`), `get_test_run` (constant `state:complete`).

Many catalog summaries promise more than the handler returns. Read the handler, not the summary. Examples: `get_scene_tree` returns a flat list capped at depth × 100 lines; `screenshot` starts `HighResShot` and returns a file path and size, not a PNG; `get_actor` returns class and transform, no components; `get_world_info` returns the name and two counts; `compile_bp` returns counts, no messages.

## Reply encoding

`JsonHelper::Ok` escapes double quotes and nothing else. A handler must pass newlines as the two characters `\n`, escape backslashes, and leave quotes alone. Some handlers break this rule, and a strict JSON parser then rejects the reply:

- Real newlines in multi-line replies: `list_anims`, `list_assets`, `list_bp_variables`, `get_material`, `list_material_params`, `get_sequence`, `get_keys`, `get_log`.
- Quotes escaped twice, so a label with a quote breaks: `get_scene_tree`, `get_actor`.

`get_log` captures only lines written after its first use.

## Access, writes and undo

- The listener is bound to loopback and has no login. Any local process can send commands, including `execute_console_cmd`.
- `load_level` calls `FEditorFileUtils::LoadMap` without saving or asking. The catalog summary says it saves first; it does not.
- Tools address actors by label, and the first match wins. `create_actor` also uses the label as the object name; `rename_actor` changes only the label, so the old name stays taken. A name already in use takes Unreal's fatal spawn path.
- `save_level` refuses a map that was never saved. `import_asset` saves what it imports. `create_material`, `set_material_param`, `set_bp_variable`, `add_track` and `set_key` leave assets unsaved, and `save_level` does not save them: save in the editor.
- These handlers open an editor transaction: actor create, delete, rename and property; the four transform setters; component add and remove; material assign and parameter; Blueprint variable. Level load, asset, timeline, animation, Niagara and console commands do not. Undo has no test, and `undo_last` is not routed.

## Settings

Only the port has an effect. The security level, mutation mode, auto connect, category toggles and presets are stored but never read. Do not treat them as access control. The toolbar shows `MCP: On` when any TCP client is connected.

The settings generator reads `true` and `false` in `dsl/settings.biome` as strings, so the generated header says mutation mode defaults to true.

## Extension points

A new tool needs all of these. Generation covers only the second.

1. An entry in `dsl/unreal-tools.biome` with `HANDLER`, `MODULE` and `ARG` lines.
2. Regenerated files.
3. A handler branch in `cpp/Commands/` that reads `args` with the same names and types.
4. **The name in `cpp/CommandRouter.cpp`**, and the include for a new handler file.
5. A new engine module in `BiomeMCP.Build.cs`, if the handler needs one.
6. The same handwritten change in the bundled project's plugin, then a build and a probe.
7. For a new catalog entry, the `107` assertions in `server/tests/test_dsl_codegen.py` and `test_server_registration.py`.
8. [Recompute the routing counts](development.md#recompute-the-routing-counts) and update `README.md`, `docs/setup.md`, `AI/README.md`, the tables above and `development.md`.

Without the generator you can still route an existing tool: do steps 3 to 6 and 8. Do not edit the catalog by hand.

No test compares the live router or the argument names with the catalog.

**Before you route `read_file`, `write_file`, `list_dir`, `search_files` or `batch`:** the file handlers do not collapse `..` (and two of them check nothing), so paths can leave the project, and `batch` reaches every generated name. The listener has no login.

Making MCP calls work takes three changes: call `connect()` from `py/server.py`, send arguments under `args` in `_raw_send`, and align the DSL argument names with the handlers. No test inspects the sent frame; add one.
