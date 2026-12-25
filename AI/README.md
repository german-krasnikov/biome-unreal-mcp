# Maintaining Unreal Biome MCP

This repository is an experimental Unreal Engine 5.8 editor plugin that listens on a loopback TCP port.
A Python package adds an offline tool catalog and an MCP server that lists tools but cannot run them.
A DSL generates the catalog and several Python and C++ tables.

## State at this commit

- **The standalone plugin refers to a missing header.** `unreal-plugin/Source/BiomeMCP/Private/Generated/CommandRouter.g.cpp` includes `ToolHandlers.g.h`, which is not in the repository. The copy in `uetestproject/Plugins/BiomeMCP/` has explicit includes instead.
- **The plugin answers 57 of the 107 catalog tools.** The other 50 return `Unknown command`.
- **The Python bridge sends arguments at the top level.** The plugin reads them under `args`.
- **The MCP stdio server never connects its bridge**, so every tool call fails.
- **Python CI is red.** See [why](development.md#ci).

Editor-side behaviour in this folder is read from source. The only recorded editor calls are in [claude-code.md](../docs/claude-code.md) and [cli-gallery.md](../docs/cli-gallery.md). The plugin was not built for this folder.

Details and source references: [architecture.md](architecture.md).

## Where things live

| Path | Contents |
| --- | --- |
| `dsl/` | Catalog, wire and settings sources, and the generators |
| `server/src/unreal_mcp/` | CLI, TCP bridge, MCP server, generated catalog |
| `server/tests/` | Python tests. There are no C++ tests |
| `unreal-plugin/` | Canonical plugin source |
| `uetestproject/` | Disposable UE 5.8 project with its own copy of the plugin |
| `scripts/` | Plugin sync and a live tool sweep. Read [Safety](#safety) first |
| `docs/` | Published site: setup, catalog, recorded runs, probe scripts |
| `.github/` | Python CI, documentation build and deploy |
| `architecture.layers` | Dependency rule for review: `dsl` → server → plugin. Not enforced |

## Who owns which fact

Edit the owner. Never edit the generated output by hand.

| Fact | Owner | Generated from it |
| --- | --- | --- |
| Tool names, effects, arguments, summaries | `dsl/unreal-tools.biome` | `server/src/unreal_mcp/tools/_generated_catalog.py`, `_generated_server.py`, `_generated_blast.py`, `_generated_effort_levels.py`, `_generated_expect.py`, `_generated_help.py`, `_generated_reads.py`, `_generated_tags.py` and `catalog_params.py` in the same folder; the catalog table in `docs/tools.md`; `CommandRouter.g.cpp` and `ToolRoster.g.cpp` in the plugin's `Private/Generated/` |
| Plugin frame limit and fallback port range; Python default port | `dsl/protocol.biome` | `_generated_protocol.py`, `unreal-plugin/Source/BiomeMCP/Public/ProtocolConstants.h` |
| Plugin default port | `Port` in `unreal-plugin/Source/BiomeMCP/Private/BiomeMCPSettings.h` | Handwritten |
| Settings tables | `dsl/settings.biome` | `_generated_settings.py`, `Private/Generated/BiomeMCPSettingsSchema.g.h` |
| Generator revisions and the list of compiler outputs | `dsl/biome.project`, `dsl/project.lock` | The `GENERATE` lines name `catalog_params.py`, the table in `docs/tools.md`, the two C++ files and the `generate.py` step |
| Hashes of generator inputs and outputs | `dsl/generate.py` | `dsl/content-lock.json`, which is not committed |
| Which commands the plugin answers | `unreal-plugin/Source/BiomeMCP/Private/CommandRouter.cpp` | Handwritten |

Port 9800 is also written in `dsl/protocol.biome`, `dsl/settings.biome`, `server/src/unreal_mcp/cli.py` (two `--port` defaults), `docs/editor-probe.py`, `docs/scene-workflow.py`, `scripts/sync_plugin.sh` and `scripts/test_live_tools.py`, and `server/tests/test_constants.py` asserts it. To change it, change them all. The rest of `protocol.biome` changes no behaviour; Python takes its frame limit from `biome_mcp`.

The editor's settings panel is handwritten in `Private/BiomeMCPSettings.h`. The generated settings header is not included anywhere.

## Commands

List the catalog without Unreal, from `server/`:

```sh
uv venv
uv pip install --no-deps -e .
uv run --no-sync uebiome list
```

It prints 107 lines. A listed tool is not necessarily a working one.

Check a running editor, from the repository root ([build and launch](../docs/setup.md)):

```sh
python3 docs/editor-probe.py ping
```

It prints `pong`. Add `--port` if the Output Log shows another port than 9800.

Lint, tests, generation and the documentation build: [development.md](development.md).

## Safety

- Work on the disposable `uetestproject`, not on a project you care about. `load_level` drops unsaved changes, and creating an actor with a name already in use, including by a renamed actor, can crash the editor.
- Do not run `scripts/sync_plugin.sh`. It copies the router with the missing header over the buildable copy. If its build succeeds and you did not pass `--no-restart`, it also kills and restarts the test editor. The README beside the bundled plugin still recommends it.
- `scripts/test_live_tools.py` cannot start: it imports `biome_parser`, which is not in the repository. Do not repair it casually: it calls every catalog tool, destructive ones included, on port 9800.
- The files under `uetestproject/Source/` carry Epic Games copyright notices. The MIT license does not cover them.

## Files in this folder

- [architecture.md](architecture.md): paths, request flow, what works and what fails, invariants, extension points.
- [development.md](development.md): change and verify, tests, CI, generator, plugin build, recording evidence.
- [Tool catalog](../docs/tools.md): generated names, effects and summaries. It describes interfaces, not working behaviour.
