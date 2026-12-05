# biome-unreal-mcp

MCP server for Unreal Engine 5.8 Editor automation. 107 tools across 22 categories,
powered by the [biome-mcp](https://github.com/german-krasnikov/biome-mcp) framework.

## Architecture

```
MCP client ──stdio──> Python MCP server ──TCP 9800──> C++ BiomeMCP editor plugin
                        │                                │
                  FastMCP + BiomeCLI            CommandRouter (107 handlers)
                  CommandResult + BiomeError        FScopedTransaction for undo
                  DSL codegen (_generated_*)        22 command families
```

- **107 tools** generated from `dsl/unreal-tools.biome` (single source of truth)
- **22 C++ command handlers** dispatched on the game thread via `FTSTicker`
- **22 tool categories**: Scene, Actors, Transform, Components, Materials, Animation, VFX, Timeline, Blueprint, Viewport, Console, Play, Assets, System, Delegates, Editor, Files, Settings, Verify, Testing, Batch, Meta
- **25 core ABC adapters** from [biome-game-engine-core-mcp](https://github.com/german-krasnikov/biome-game-engine-core-mcp)
- **MCP Skills**: `biome://catalog` resource + `batch_guide` prompt for LLM self-discovery
- **314+ Python tests**, CI on GitHub Actions

## biome-mcp Integration

Built on the shared [biome-mcp](https://github.com/german-krasnikov/biome-mcp) framework:

| Module | Usage |
|---|---|
| FastMCP 4.2.6 | Native stdio server with compact tool schemas and strict arguments |
| `CommandResult` | Typed responses (`.text` for LLM, `.data` for structured) |
| `BiomeError` | Error taxonomy with `ErrorCode` enum |
| `BiomeCLI` + `ToolProvider` | Unified CLI framework (`list`, `call`, `describe`, `shell`) |
| `Transport` | TCP framing, heartbeat, command ledger (re-exports) |
| `SendPipelineMixin` | Shared send queue with retry (re-export) |

## Tools

| Category | Tools | Examples |
|---|---:|---|
| Scene | 7 | `get_scene_tree`, `find_nodes`, `scene_diff`, `fingerprint` |
| Actors | 11 | `create_node`, `duplicate_node`, `describe_node`, `inspect` |
| Transform | 6 | `get_world_transform`, `set_position`, `get_spatial_context` |
| Components | 5 | `add_component`, `set_component_property` |
| Materials | 5 | `create_material`, `set_material_property`, `assign_material` |
| Animation | 5 | `list_animations`, `play_animation`, `set_animation_property` |
| VFX | 4 | `get_particle_system`, `play_particles`, `set_particle_property` |
| Timeline | 7 | `get_sequence`, `add_track`, `set_keyframe`, `remove_track` |
| Blueprint | 4 | `get_bp`, `set_bp_variable`, `compile_bp` |
| Viewport | 4 | `screenshot`, `screenshot_game`, `get_camera`, `set_camera` |
| Console | 5 | `get_console_logs`, `execute_console_cmd`, `mark_console`, `get_console_logs_since` |
| Play | 4 | `enter_play_mode`, `exit_play_mode`, `is_playing`, `get_play_state` |
| Assets | 6 | `list_assets`, `create_asset`, `delete_asset`, `rescan_assets` |
| System | 6 | `ping`, `get_version`, `sync_compilation`, `doctor`, `get_capabilities` |
| Delegates | 4 | `list_delegates`, `bind_delegate`, `unbind_delegate` |
| Editor | 7 | `undo`, `get_selection`, `select_node`, `describe_class` |
| Files | 4 | `read_file`, `write_file`, `list_dir`, `search_files` |
| Settings | 3 | `get_project_setting`, `set_project_setting`, `get_editor_pref` |
| Verify | 4 | `validate_references`, `scan_scene`, `verify_after_change` |
| Testing | 3 | `run_tests`, `get_test_run`, `run_tests_wait` |
| Batch | 1 | `execute_batch` (one undo transaction) |
| Meta | 2 | `set_effort`, `get_effort` |

The [tool declarations](dsl/unreal-tools.biome) list the public names and arguments.
Use `get_actor` for the label, class, and transform, `describe_node` for details including
visibility, bounds, and components, and `get_node_properties` for editable Unreal properties.
For CLI batches, call `unreal-biome-mcp execute_batch 'commands=[{"cmd":"get_version"}]'`
with public tool names in the command array.

## Requirements

- Unreal Engine 5.8
- Python 3.11+, [uv](https://docs.astral.sh/uv/)
- uv and access to the pinned Biome dependencies

## Quick Start

1. **Install the plugin.** Copy `unreal-plugin/` to `<Project>/Plugins/BiomeMCP/`.
2. **Build and open the editor.**
3. **Install the server:**
   ```bash
   cd server && uv sync --locked
   ```
4. **CLI:**
   ```bash
   uv run unreal-biome-mcp version        # 0.1.0
   uv run unreal-biome-mcp list           # 107 tools
   uv run unreal-biome-mcp call ping      # pong
   uv run unreal-biome-mcp doctor         # health check
   uv run unreal-biome-mcp serve                        # start the full MCP profile
   uv run unreal-biome-mcp serve --profile compact      # advertise discovery, help, read, and edit
   uv run unreal-biome-mcp skills unreal-batch          # the same batch guide published through MCP
   uv run unreal-biome-mcp configure      # print MCP client config JSON
   ```

### Bounded tree reads and Niagara parameters

The full profile keeps the original text response for `get_scene_tree` without formatting
options. Use `format="json"` with `max_nodes` for a bounded result with stable actor GUIDs.
`max_nodes` also bounds reads with legacy format and selects the bounded text response.
Use an actor GUID as `root_id` to read a branch or as `actor_id` to rename that exact actor,
including actors that share a display label. To rename by display label, specify only `label`.
Duplicate labels are rejected rather than choosing an actor arbitrarily.
To page direct children, pass
`children_only=true` and reuse the returned `next_cursor` for that same root. If the editor
rejects a stale cursor, reread the first page. The response is bounded, but each page still
checks the full direct-child list for changes.

`get_particle_system` returns the component name, assigned asset, and exposed parameter types
and values. Use the tree GUID as `actor_id`, or a unique display label as `label`.
Legacy GUIDs in `label` still work if there is no conflicting literal label. When the actor has multiple
Niagara components, pass the desired name as `component` for reads, writes, play, or stop.
An ambiguous call returns the available names. `stop_particles` stops the selected
component immediately. The setter accepts a declared
parameter name with an optional `User.` prefix. It takes float, int32, and true/false values
as text, or comma-separated components for Vec3 and linear RGBA.

### Verification and batch errors

`validate_references` checks direct editable soft asset properties on level actors, including
fixed-size arrays. It does not walk components, nested structures, or dynamic containers.
If an outer asset exists but its subobject cannot be resolved, the path is reported in
`unverified_subobjects`. A missing outer asset still counts as missing. `verify_after_change` adds
Live Coding activity to this report. It does not run a compile or prove that the project compiles.

`execute_batch` continues after an editor row error but returns an MCP error or a nonzero CLI
exit, with zero-based failed row indices. Successful edits remain applied until undone.

## Editor Settings

**Project Settings > Plugins > Biome MCP**:
- Port (9800), Security Level, Auto-connect, Mutation Mode
- 22 per-category tool toggles
- Presets: Minimal, Full, No Visuals

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `UNREAL_MCP_HOST` | `127.0.0.1` | Editor host |
| `UNREAL_MCP_PORT` | `9800` | Editor TCP port |
| `UNREAL_MCP_CONNECT_TIMEOUT` | `5.0` | Connect timeout (seconds) |
| `UNREAL_MCP_MAX_RETRIES` | `3` | Retry count |

## Development

```bash
cd server && uv run --locked python -m pytest tests -q   # Python tests
python3 dsl/generate.py --check                  # verify generated files
python3 dsl/generate.py                          # regenerate from DSL
bash scripts/sync_plugin.sh                      # sync + build + restart UE
bash scripts/sync_plugin.sh --no-restart         # sync + build only
```

## Related Projects

- [biome-mcp](https://github.com/german-krasnikov/biome-mcp) — shared MCP/CLI framework
- [biome-game-engine-core-mcp](https://github.com/german-krasnikov/biome-game-engine-core-mcp) — shared editor ABCs
- [unity-biome-mcp](https://github.com/german-krasnikov/unity-biome-mcp) — Unity MCP server
- [biome-godot-mcp](https://github.com/german-krasnikov/biome-godot-mcp) — Godot MCP server
