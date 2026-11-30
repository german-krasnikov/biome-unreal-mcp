# Changelog

All notable changes to biome-unreal-mcp are documented here.

## [Unreleased]

### biome-mcp Framework Migration (Phase 1)

- **CompactMCP** with `strip_titles` + `forbid_extra_properties` schema hooks replaces raw MCPServer.
- **CommandResult** typed responses — all 107 tools return `.text` instead of `json.dumps(dict)`.
- **BiomeError** in bridge — connection errors use `ErrorCode.CONNECTION_LOST` taxonomy.
- **BiomeCLI** + `ToolProvider` replaces argparse CLI — gains `describe`, `shell`, `batch`, `help` builtins.
- **Required-arg validation** via `UnrealMCP` subclass — intercepts pydantic field errors.
- **DSL `biome.project`** + `content-lock.json` for SHA256 freshness verification.

### Shared Benefits (Phase 3)

- **MCP Skills**: `biome://catalog` resource (107 tools, 22 categories) + `batch_guide` prompt.
- **Batch metrics**: result includes `_metrics` with command count and round-trips saved.

### Tool Expansion (57 → 107)

- 8 new categories: Delegates, Editor, Files, Settings, Verify, Testing, Batch, Meta.
- Extended: Scene +3, Actors +6, Console +3, Play +1, Viewport +1, Assets +3, Timeline +1, Components +1, Transform +1, System +2.
- 8 new C++ command handler files + 10 updated handlers.
- DSL codegen now derives C++ includes dynamically from HANDLER declarations.
- 11 generated output files (catalog, protocol, C++ router, C++ roster, server, blast, effort, expect, help, reads, tags).

### Editor Settings

- `UBiomeMCPSettings` (UDeveloperSettings) in Project Settings > Plugins > Biome MCP.
- 22 per-category tool checkboxes + 3 presets (Minimal, Full, No Visuals).
- Toolbar button with real connection status from ConnectionHandler.

### Core ABC Adapters

- 25 adapters implementing biome-game-engine-core-mcp ABCs (ISceneGraph, IMaterialSystem, IAnimationSystem, IVFXSystem, ITimelineSystem, IConsoleLog, IViewportCapture, IPlayMode, ITransformSystem, ISignalSystem, INodeOps, IFilesystem, IProjectSettings, IEditorOps, IPropertySystem, ICompileSystem, IAssetManager, IBatchSystem, IVerifySystem, ITestingSystem).

### Fixed

- `save_level` returns error on untitled map instead of opening Save As dialog.
- `screenshot` uses `HighResShot` exec to avoid render-thread deadlock.
- `remove_component` guards against native components.
- `inspect` validates empty labels parameter.
- MCP server migrated from FastMCP (mcp v1) to MCPServer/CompactMCP (mcp v2).

### Phase 0-5 (initial implementation)

- Python package `unreal_mcp` with TCP bridge, env-driven constants, doctor health check.
- C++ BiomeMCP editor plugin: module, wire layer, JSON helper, command router, TCP handler.
- 57 tools across 14 categories (Scene, Actors, Transform, Components, Materials, Animation, VFX, Timeline, Blueprint, Viewport, Console, Play, Assets, System).
- Protocol and tool-catalog DSL sources with code generators.
- `sync_plugin.sh` for autonomous CLI build + restart.
- `uetestproject/` test project with BiomeMCP plugin.
