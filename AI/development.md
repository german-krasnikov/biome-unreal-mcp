# Development

## Change and verify

| Change | Source | Verification |
| --- | --- | --- |
| Tool name, arguments or effect | `dsl/unreal-tools.biome` | Regenerate, [check names and routes](#check-names-and-routes), compare the arguments with the handler |
| Editor behaviour | `unreal-plugin/Source/BiomeMCP/Private/`, `Public/` | [Sync the bundled copy](#plugin-copies-and-build), build it, restart the editor, send the command, read the value back |
| Wire constant | `dsl/protocol.biome` | Regenerate; `server/tests/test_bridge.py`, `test_constants.py` |
| Bridge, CLI or server | `server/src/unreal_mcp/` | Tests below. A catalog listing does not prove that a call works |
| Generator | `dsl/generate.py`, `generate_catalog.py`, `generate_protocol.py`, `biome_parser.py`, `biome.project` | `server/tests/test_dsl_codegen.py`, which needs the compiler |
| Documentation site | `docs/`, `mkdocs.yml` | Documentation build below |

## Tests and lint

From `server/`:

```sh
uv sync --locked
uv run --locked python -m pytest tests -q
```

The result is **334 passed, 7 skipped**. The seven need the DSL compiler; with it the result is 341 passed.

From the repository root:

```sh
uvx ruff check server/src/ --config server/pyproject.toml
python3 dsl/check_content_lock.py
```

Expect `All checks passed!` and `Verified 20 committed DSL sources and outputs.`

The tests cover framing, connection and reconnection against a mock server, public names, batch translation, server registration and the generated tables. `test_plugin_contract.py` compares the catalog's arguments with the handlers and the two plugin copies with each other. No offline test runs C++.

### Test in Unreal

From `server/`, on macOS with Unreal Engine 5.8 and Xcode. No editor window opens:

```sh
uv run --locked python tests/live_reference/run.py --engine "/path/to/UE_5.8"
```

It builds a temporary project from `unreal-plugin/`, starts it on a free port and stops it at the end. The last line is `edits: 91 checks passed, 0 failed`. On December 25, 2026 this took about two minutes with Unreal Engine 5.8.4.

- `run.py`: reference checks. `tree_cases.py`: bounded tree reads and `rename_node`.
- `edit_cases.py`: create, move, turn, scale, copy, components, batch and undo. `EditFixture.cpp` dumps the scene without the plugin, so a handler cannot confirm its own mistake. Add a case there when you change a handler.

[`server/tests/live_niagara/`](../server/tests/live_niagara/README.md) is a second suite for the particle tools. It needs rendering. The repository holds no recorded result of it.

If the editor crashes, Unreal sends Epic a crash report on its own in unattended mode. To prevent that, set `bSendUnattendedBugReports=False` under `[/Script/UnrealEd.CrashReportsPrivacySettings]` in Unreal's `EditorSettings.ini`.

## Generator

```sh
python3 dsl/generate.py --check
```

It needs more than a public checkout: a sibling `../biome-game-engine-core-mcp` with `dsl/product_codegen.py`, a DSL compiler that is not public at the `TOOLCHAIN` revision in `dsl/biome.project`, and Node.js. Without `--check` it rewrites the generated files and `dsl/content-lock.json`, so read the diff. It does not update the bundled project's plugin or `docs/tools.md`.

Without the compiler you cannot change a file listed in `dsl/content-lock.json`: CI compares the hashes.

## Catalog table

`docs/tools.md` holds the output of the compiler's `mdtools` template between its `biome:begin catalog` and `biome:end catalog` lines. It is not a `GENERATE` step, because the tests render the project into temporary folders where that file does not exist. After a catalog change, render it with the compiler or edit the changed rows, then run the check below.

## Check names and routes

From the repository root. It reads files and connects to nothing:

```sh
python3 - <<'PY'
import pathlib, re

ns = {}
exec(pathlib.Path("server/src/unreal_mcp/tools/_generated_catalog.py").read_text(), ns)
tools = ns["TOOL_CATALOG"]
router = pathlib.Path("unreal-plugin/Source/BiomeMCP/Private/Generated/CommandRouter.g.cpp").read_text()
routed = set(re.findall(r'Cmd == TEXT\("(\w+)"\)', router))
wire = {tool["wire_command"] for tool in tools.values()}
rows = re.findall(r"^\| `(\w+)` \| (\w+) \| (\w+) \| (.*) \|$", pathlib.Path("docs/tools.md").read_text(), re.M)
table = [(n, t["category"], t["effect"], t["summary"]) for n, t in tools.items()]
print(len(tools), len(wire & routed), len(wire - routed), rows == table)
PY
```

It prints `107 107 0 True`.

## CI

`.github/workflows/ci-python.yml` runs lint, the tests on Python 3.11 and 3.12 on Linux and macOS, and the content lock. None of the jobs needs a private checkout. `.github/workflows/pages.yml` is separate and builds the documentation. No job builds the plugin.

## Plugin copies and build

`uetestproject/Plugins/BiomeMCP/` is a build copy of `unreal-plugin/`. Sync and build it on macOS with:

```sh
./scripts/sync_plugin.sh --no-restart
```

Without `--no-restart` the script also kills and restarts the test editor. To copy the source only:

```sh
rsync -a --delete unreal-plugin/Source/ uetestproject/Plugins/BiomeMCP/Source/
```

`diff -rq unreal-plugin uetestproject/Plugins/BiomeMCP` must name nothing but the bundled `README.md`. `test_plugin_contract.py` compares the sources.

The build command alone is in the [setup guide](../docs/setup.md). On December 25, 2026 it and the scene steps ran from a fresh clone on an Apple Silicon Mac. Windows and Linux steps are not documented.

## Documentation build

In a virtual environment with `mkdocs-material==9.7.6`:

```sh
bash .github/scripts/build-pages.sh "$(mktemp -d)/site"
```

It builds `docs/` with `--strict`. `README.md` and `AI/` are not part of the site.

## Traps

- `ping` is answered on the socket thread. It passes while the game thread is blocked and proves nothing about routing. `get_version` crosses both.
- Public names and plugin commands differ for 35 tools. On the port use the `CMD` name, over MCP and in `execute_batch` rows the public one.
- `uebiome` without a subcommand starts the MCP server and waits on standard input.
- `uebiome batch` does not exist. Use `uebiome execute_batch 'commands=[{"cmd":"get_version"}]'`.

## Recording evidence

Record the revision, the UE version, the port and the route you actually used (framed TCP, CLI or MCP). Use the bundled project, run each actor-creating step once per level, and keep the level unsaved. The [recorded run](../docs/claude-code.md) and its [data](../docs/assets/claude-code-capture.json) are the current example. Do not present a catalog listing or a `ping` as proof that a tool works.
