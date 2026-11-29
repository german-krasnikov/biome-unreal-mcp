# Changelog

All notable changes to biome-unreal-mcp are documented here.

## [Unreleased]

### Phase 0: Scaffolding

- Python package `unreal_mcp` with a FastMCP entry point, env-driven constants, and a
  `doctor` health check.
- C++ `BiomeMCP` editor plugin skeleton: module, wire layer, JSON helper, command
  router, and TCP connection handler.
- Protocol and tool-catalog sources in `dsl/`, with code generators.

### Phase 1: Wire protocol

- TCP bridge with connect, send, and close. Framing uses the 4-byte big-endian length
  prefix from `biome_mcp`.
- Project identity check on connect.
- Reconnect after close.

### Phase 2: Core commands (24 tools)

- Scene (4), actors (5), transform (5), components (4), console (2), and system (4)
  tool wrappers.
- Adapters for transform, scene, actor, component, and console.
- C++ handlers for scene, actor, transform, and component commands. Actor mutations run
  inside editor transactions, so they can be undone.

### Phase 3: Creative commands (24 tools)

- Materials (5), animation (5), VFX/Niagara (4), timeline (6), and Blueprint (4) tool
  wrappers.
- Adapters for materials, animation, VFX, and timeline.
- C++ handlers for material instances, skeletal mesh animation, Niagara activation and
  parameters (editor builds only), level sequence tracks and keys, and Blueprint
  compile and class-default properties.

### Phase 4: DSL codegen (57 tools in 14 categories)

- `dsl/unreal-tools.biome` catalog with all 57 tools and `dsl/protocol.biome` with the
  wire constants.
- `dsl/generate.py` generates the Python catalog, the C++ command router, the tool
  roster, the Python protocol constants, and `ProtocolConstants.h`. `--check` fails
  when generated files are stale.

### Phase 5: Viewport, Play In Editor, and assets (9 tools)

- Viewport: `screenshot` (PNG as base64), `get_camera`, `set_camera`.
- Play In Editor: `start_pie`, `stop_pie`, `is_playing`.
- Assets: `list_assets`, `import_asset`, `get_asset_info`.
- Console capture buffer for `get_log` and `execute_console_cmd`.
- System handlers extracted from the router: `ping`, `get_version`, `sync_ue`,
  `get_compile_status`.

### Fixed

- Default port is 9800 (was 9700 in Phase 0).
- JSON string extraction accepts both `"key":"value"` and `"key": "value"`.
- Result waits time out after 30 seconds instead of blocking forever.
- Socket cleanup no longer races with `Stop()`.
- Framing round trip is covered by a real write/read test.

### Known limitations

- The MCP server does not start on the locked `mcp` 2.3.0. `server.py` imports the
  removed `mcp.server.fastmcp` module.
- The MCP server registers only `ping`. The 57 tools are not callable from an MCP client
  until `register_all()` is wired into the server.
- The `unreal_mcp.cli` console scripts declared in `pyproject.toml` do not exist yet.
- The Python side does not discover the fallback port (9801-9899).
- `biome_editor` is imported but not declared as a dependency.
