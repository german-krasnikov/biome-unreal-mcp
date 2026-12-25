# Maintaining Unreal Biome MCP

This repository is an experimental Unreal Engine 5.8 editor plugin that listens on a loopback TCP port.
A Python package puts an MCP server and the `uebiome` command in front of it.
A DSL generates the tool catalog, the server's tool functions and the plugin's command router.

## State at this commit

- **The plugin routes all 107 catalog tools.** The generated router is the live one.
- **Eight tools do not work through MCP or `uebiome`.** The catalog and the plugin disagree on argument names. Five of them report success anyway. See [the table](architecture.md#where-the-catalog-and-the-plugin-disagree).
- **`duplicate_node` makes a wrong copy** of a rotated or scaled actor on every route and reports success. See [why](architecture.md#ok-does-not-prove-the-change).
- **Both plugin copies have the same source.** Edit `unreal-plugin/`, then sync the bundled one.
- **The Python side is tested offline.** It ran over stdio against a stand-in for the editor's port.
- **No editor run is recorded for the MCP route.** The recorded editor calls in [claude-code.md](../docs/claude-code.md) and [cli-gallery.md](../docs/cli-gallery.md) used scripts and an earlier plugin. Editor behaviour in this folder is read from source, and the plugin was not built for it.

Details and source references: [architecture.md](architecture.md).

## Where things live

| Path | Contents |
| --- | --- |
| `dsl/` | Catalog, wire and settings sources, the generators and the content lock |
| `server/src/unreal_mcp/` | MCP server, CLI, TCP bridge, generated catalog |
| `server/tests/` | Offline Python tests; `live_niagara/` and `live_reference/` need an Unreal installation |
| `unreal-plugin/` | Canonical plugin source |
| `uetestproject/` | Disposable UE 5.8 project with a build copy of the plugin |
| `scripts/` | Plugin sync and a live tool sweep. Read [Safety](#safety) first |
| `docs/` | Published site: setup, catalog, recorded runs, probe scripts |
| `.github/` | Python CI, documentation build and deploy |
| `architecture.layers` | Dependency rule for review: `dsl` → server → plugin. Not enforced |

## Who owns which fact

Edit the owner. Never edit the generated output by hand.

| Fact | Owner | Generated from it |
| --- | --- | --- |
| Public tool names, plugin command names (`CMD`), effects, arguments, summaries | `dsl/unreal-tools.biome` | `_generated_catalog.py`, `_generated_server.py`, `_generated_blast.py`, `_generated_effort_levels.py`, `_generated_expect.py`, `_generated_help.py`, `_generated_reads.py`, `_generated_tags.py` in `server/src/unreal_mcp/tools/`; `CommandRouter.g.cpp`, `ToolHandlers.g.h` and `ToolRoster.g.cpp` in the plugin's `Private/Generated/` |
| Catalog table on the site | `dsl/unreal-tools.biome` | `docs/tools.md`, [updated separately](development.md#catalog-table) |
| Argument names the plugin reads | The handlers in `unreal-plugin/Source/BiomeMCP/Private/Commands/` | Handwritten |
| Plugin frame limit and fallback port range; Python default port and session timeout | `dsl/protocol.biome` | `_generated_protocol.py`, `unreal-plugin/Source/BiomeMCP/Public/ProtocolConstants.h` |
| Plugin default port | `Port` in `unreal-plugin/Source/BiomeMCP/Private/BiomeMCPSettings.h` | Handwritten |
| Toolbar status texts and settings tables | `dsl/settings.biome` | `Private/Generated/BiomeMCPSettingsSchema.g.h`, `_generated_settings.py` |
| Generator revisions and compiler outputs | `dsl/biome.project`, `dsl/project.lock` | The `GENERATE` lines name the three C++ files and the `generate.py` step |
| Hashes of generator inputs and outputs | `dsl/generate.py` | `dsl/content-lock.json`, checked in CI |
| Python dependencies | `server/pyproject.toml`, `server/uv.lock` | The revision of `biome-editor-core` must equal the `CONSTRUCTS` revision in `dsl/biome.project` |

Port 9800 is also written in `dsl/protocol.biome`, `dsl/settings.biome`, `docs/editor-probe.py`, `docs/scene-workflow.py`, `scripts/sync_plugin.sh` and `scripts/test_live_tools.py`, and `server/tests/test_constants.py` asserts it. To change it, change them all.

## Commands

From `server/`, without Unreal:

```sh
uv sync --locked
uv run --locked uebiome list
```

The last line is `Shows 107 tools. Use --ns, --effect, --grep to narrow.` A listed tool is not necessarily a working one.

Check a running editor ([build and launch](../docs/setup.md)), from the repository root:

```sh
python3 docs/editor-probe.py ping
```

It prints `pong`. Add `--port` if the Output Log shows another port than 9800.

Tests, lint, generation, plugin sync and the documentation build: [development.md](development.md).

## Safety

- Work on the disposable `uetestproject`, not on a project you care about. `load_level` drops unsaved changes, and creating an actor with a name already in use, including by a renamed actor, can crash the editor.
- `uebiome` commands and the MCP server talk to whatever listens on `UNREAL_MCP_PORT`. Set that variable to a free port for offline work, but not for the tests: `test_constants.py` checks the default.
- `scripts/sync_plugin.sh` without `--no-restart` kills and restarts the test editor.
- Do not run `scripts/test_live_tools.py`. It sends every catalog name to port 9800 without arguments, `save_level` and `execute_batch` included. The plugin does not know 35 of the names.
- The files under `uetestproject/Source/` carry Epic Games copyright notices. The MIT license does not cover them.

## Files in this folder

- [architecture.md](architecture.md): routes, request flow, argument mismatches, invariants, extension points.
- [development.md](development.md): change and verify, tests, CI, generator, plugin copies, recording evidence.
- [Tool catalog](../docs/tools.md): public names, effects and summaries. It describes interfaces, not working behaviour.
