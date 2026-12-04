# biome-unreal-mcp

MCP server for Unreal Engine 5.8 Editor automation. A Python MCP server talks to a
C++ editor plugin over TCP on port 9800.

> [!WARNING]
> Experimental (0.1.0). The running MCP server currently exposes only `ping`.
> The 57 tools are defined in the DSL catalog, wrapped in Python, and routed in C++,
> but `server/src/unreal_mcp/server.py` does not call `register_all()` yet. See
> [Known limitations](#known-limitations).

## What it does

Editor automation for UE 5.8 across 14 areas: scene, actors, transforms, components,
materials, animation, Niagara VFX, level sequences, Blueprints, viewport, console,
Play In Editor, assets, and system health.

## Playable demo

Play [Blueprint Sandbox](https://german-krasnikov.github.io/biome-html/unreal/unreal.html) in your browser or view the [Unreal Engine demo gallery](https://german-krasnikov.github.io/biome-html/unreal/).

## Architecture

```mermaid
flowchart LR
    Client["MCP client"] -- stdio --> Server["Python MCP server<br/>server/src/unreal_mcp"]
    Server -- "TCP 9800, JSON,<br/>4-byte big-endian length" --> Plugin["BiomeMCP editor plugin<br/>unreal-plugin/"]
    Plugin --> Router["CommandRouter<br/>57 generated cases"]
    Router --> Handlers["Command handlers<br/>14 families"]
```

- **Threads:** socket I/O runs on worker threads. Commands other than `ping` are
  queued and executed on the game thread, drained by an `FTSTicker` each frame.
- **Ports:** the plugin binds 9800 first. If it is taken, it scans 9801-9899 and logs
  the warning `Port ... unavailable`. The Python side reads only `UNREAL_MCP_PORT`
  (default 9800), so set that variable to the port the editor actually bound.
- **Single source of truth:** `dsl/unreal-tools.biome` and `dsl/protocol.biome`
  generate the Python catalog, the C++ router, and the protocol constants.

## Tools

| Category | Count | Examples |
|---|---:|---|
| Scene | 4 | `get_scene_tree`, `load_level`, `save_level` |
| Actors | 5 | `create_actor`, `delete_actor`, `set_actor_property` |
| Transform | 5 | `get_transform`, `set_position`, `set_rotation` |
| Components | 4 | `add_component`, `list_components` |
| Materials | 5 | `create_material`, `set_material_param`, `assign_material` |
| Animation | 5 | `list_anims`, `play_anim`, `stop_anim` |
| VFX | 4 | `get_niagara`, `play_niagara`, `set_niagara_param` |
| Timeline | 6 | `get_sequence`, `add_track`, `set_key` |
| Blueprint | 4 | `get_bp`, `set_bp_variable`, `compile_bp` |
| Viewport | 3 | `screenshot`, `get_camera`, `set_camera` |
| Console | 2 | `get_log`, `execute_console_cmd` |
| Play | 3 | `start_pie`, `stop_pie`, `is_playing` |
| Assets | 3 | `list_assets`, `import_asset`, `get_asset_info` |
| System | 4 | `ping`, `get_version`, `sync_ue`, `get_compile_status` |

The full list with arguments and tags is in `dsl/unreal-tools.biome`.

## Requirements

- Unreal Engine 5.8 (the test project uses `EngineAssociation` 5.8)
- Python 3.11 or newer, and [uv](https://docs.astral.sh/uv/)
- A checkout of `biome-mcp` next to this repository. `server/pyproject.toml` uses it
  as a path dependency (`../../biome-mcp`).

## Quick start

1. **Install the plugin.** Copy the contents of `unreal-plugin/` to
   `<YourProject>/Plugins/BiomeMCP/`.
2. **Build and open the editor.** On macOS, the build used by this repo is:
   ```bash
   "$UNREAL_ENGINE_ROOT/Engine/Build/BatchFiles/RunUBT.sh" <YourProject>Editor Mac Development \
     -Project="<YourProject>.uproject" -NoUBA
   ```
   Then open the project. Check the Output Log for `[BiomeMCP]` lines.
3. **Install the server.**
   ```bash
   cd server && uv sync
   ```
4. **Check the connection.** With the editor running:
   ```bash
   cd server && uv run python -m unreal_mcp.doctor
   ```
   Expected: `OK  Unreal Editor reachable at 127.0.0.1:9800`.
5. **Register the server with your MCP client.** For Claude Code:
   ```bash
   claude mcp add biome-ue -- uv run --directory /absolute/path/to/biome-ue-mcp/server python -m unreal_mcp.server
   ```
   Call `ping`. Expected result: `pong`. Only `ping` is exposed at this stage.

> [!CAUTION]
> Step 5 currently fails. The locked `mcp` 2.3.0 removed `mcp.server.fastmcp`, and
> `server.py` still imports it, so the server exits with `ModuleNotFoundError`.
> Steps 1-4 (plugin and doctor) work. See [Known limitations](#known-limitations).

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `UNREAL_MCP_HOST` | `127.0.0.1` | Editor host |
| `UNREAL_MCP_PORT` | `9800` | Editor TCP port |
| `UNREAL_MCP_CONNECT_TIMEOUT` | `5.0` | Seconds per connect attempt |
| `UNREAL_MCP_MAX_RETRIES` | `3` | Retry count |
| `UNREAL_MCP_MIN_RECONNECT_INTERVAL` | `5.0` | Minimum seconds between reconnects |
| `UNREAL_MCP_STARTUP_GRACE` | `30.0` | Startup grace period in seconds |
| `UNREAL_MCP_SESSION_TIMEOUT` | `300` | Session timeout in seconds |

## Development

```bash
# Python unit tests (no editor needed)
cd server && uv run pytest tests -m "not live" -q

# Verify generated files match the DSL sources
python3 dsl/generate.py --check

# Regenerate after editing a .biome file
python3 dsl/generate.py
```

Do not edit generated files by hand. Their headers say `do not edit`.

## Relationship to other projects

- **biome-mcp:** provides the shared TCP framing, heartbeat, and command ledger that
  `server/src/unreal_mcp/bridge/` re-exports.
- **biome-game-engine-core-mcp** (`biome_editor` package): provides the interface
  contracts that the adapters implement, such as `IMaterialSystem`, `IVFXSystem`, and
  `ITimelineSystem`. This dependency is imported but is not yet declared in
  `server/pyproject.toml`.
- **biome-dsl:** the design principles behind the `.biome` catalog. The code generator
  in `dsl/` is local and does not import biome-dsl.

## Known limitations

- `unreal_mcp.server` fails to start with the locked `mcp` 2.3.0. It imports
  `mcp.server.fastmcp`, which 2.x removed. The tests and `tools/` already use the 2.x
  `MCPServer` API, so the server entry point needs the same migration.
- `unreal_mcp.server` registers only `ping`. Wiring `register_all()` into the server
  is required before the 57 tools are callable by an MCP client.
- The `unreal-biome-mcp` and `ubiome-ue` console scripts in `pyproject.toml` point to
  `unreal_mcp.cli:main`, which does not exist. Use `python -m unreal_mcp.server` and
  `python -m unreal_mcp.doctor` instead.
- The Python side does not discover the fallback port. Set `UNREAL_MCP_PORT` manually.
- Live verification is recorded only for `ping`, `get_version`, and project identity.
