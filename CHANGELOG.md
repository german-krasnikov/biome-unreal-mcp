# Changelog

All notable changes to biome-unreal-mcp are documented here.

## [Unreleased]

### MCP clients, public names and one plugin

**Added**

- MCP clients can call the editor. The server starts without Unreal, connects on the first call and
  reconnects after an editor restart. The start page and `docs/setup.md` have the commands.
- `uebiome serve --profile compact` publishes four tools for discovery, help, reads and edits instead of 107.
- `uebiome shell`, `describe`, `doctor` and `skills`. Tools take `key=value` arguments, for example
  `uebiome get_actor label=Lamp`.
- `get_scene_tree` can return bounded text or JSON with stable actor GUIDs and page through children.
- `rename_node` and the Niagara tools accept an actor GUID. They refuse an ambiguous label.
- Typed reads and writes of exposed Niagara parameters.
- The plugin answers all 107 catalog tools. Before, it answered 57.

**Changed**

- 35 tools have new public names, for example `create_node` for `create_actor` and `execute_batch` for `batch`.
  Scripts that talk to the plugin's port keep the old command names.
- Install the Python package with `uv sync --locked`. The dependencies come from pinned public Git commits.
- `uebiome call` has no `--args` and no `--port`. Set `UNREAL_MCP_PORT` for another port.
- `execute_batch` reports the failed rows as an error. Successful edits stay applied until you undo them.
- **Scripts on the plugin's port:** replies are serialized JSON now. Lists such as `get_scene_tree` arrive with the two
  characters `\n` between rows instead of a line break. Replace them before you split a list.
- `uebiome list` groups the tools and ends with a count. Filter with `--ns`, `--effect` or `--grep`.
- `uebiome help` replaces `uebiome --help`.
- `unreal-plugin/` contains all its headers, and the bundled test project has the same source.

**Fixed**

Build the plugin again to get these.

- `create_node`, `set_world_transform`, `set_position`, `set_rotation` and `set_scale` do what the caller asks. The plugin
  expected other argument names and answered `ok` anyway. `add_component`, `remove_component` and `get_component` failed
  for the same reason. Arguments of older scripts still work.
- A position, rotation or scale that is not three numbers is an error and changes nothing. Before, it was `ok`.
- `duplicate_node` applied rotation and scale twice. It now copies like the editor, and every copy gets its own label.
- `create_node` refuses an unknown class. Before, it made an empty actor and answered `ok`. It also refuses a label that is
  in use, which could stop the editor.
- `create_node`, `duplicate_node` and `rename_node` refuse a label that Unreal would drop, such as `None`.
- `create_node` with the class `Actor` gives the actor a root, so it can be moved.
- `add_component` attaches the component to the actor instead of leaving it at the world origin. It refuses components that
  only work inside another kind of actor, such as `LandscapeComponent`.
- `remove_component` refuses a component that a Blueprint would bring back.
- The summary of `load_level` says that unsaved changes are lost.

**Known limitations**

- The file tools can reach paths outside the project folder.
- `set_node_property` and `set_component_property` answer `ok` even if Unreal cannot read the value.

### Server internals

- The MCP server runs on FastMCP 4 and rejects unknown and missing arguments.
- Resource `biome://catalog` with all tools by category, and a guide for batches.
- `dsl/content-lock.json` holds the hashes of the generator inputs and outputs. CI checks them.

### Tool Expansion (57 → 107)

- 8 new categories: Delegates, Editor, Files, Settings, Verify, Testing, Batch, Meta.
- Extended: Scene +3, Actors +6, Console +3, Play +1, Viewport +1, Assets +3, Timeline +1, Components +1, Transform +1, System +2.
- 8 new C++ command handler files + 10 updated handlers.
- DSL codegen now derives C++ includes dynamically from HANDLER declarations.
- 15 generated files, listed in `dsl/content-lock.json`.

### Editor Settings

- `UBiomeMCPSettings` (UDeveloperSettings) in Project Settings > Plugins > Biome MCP.
- 22 per-category tool checkboxes + 3 presets (Minimal, Full, No Visuals).
- Connection status in the Tools menu and the status bar.

### Core ABC Adapters

- 22 adapters for biome-game-engine-core-mcp ABCs (ISceneGraph, IMaterialSystem, IAnimationSystem, IVFXSystem, ITimelineSystem, IConsoleLog, IViewportCapture, IPlayMode, ITransformSystem, ISignalSystem, INodeOps, IFilesystem, IProjectSettings, IEditorOps, IPropertySystem, ICompileSystem, IAssetManager, IBatchSystem, IVerifySystem, ITestingSystem).

### Fixed

- `save_level` returns error on untitled map instead of opening Save As dialog.
- `screenshot` uses `HighResShot` exec to avoid render-thread deadlock.
- `remove_component` guards against native components.
- `inspect` validates empty labels parameter.

### Phase 0-5 (initial implementation)

- Python package `unreal_mcp` with TCP bridge, env-driven constants, doctor health check.
- C++ BiomeMCP editor plugin: module, wire layer, JSON helper, command router, TCP handler.
- 57 tools across 14 categories (Scene, Actors, Transform, Components, Materials, Animation, VFX, Timeline, Blueprint, Viewport, Console, Play, Assets, System).
- Protocol and tool-catalog DSL sources with code generators.
- `sync_plugin.sh` for autonomous CLI build + restart.
- `uetestproject/` test project with BiomeMCP plugin.
