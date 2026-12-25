# Development

## Change and verify

| Change | Source | Verification |
| --- | --- | --- |
| Tool name, arguments or effect | `dsl/unreal-tools.biome` | Regenerate, then [recompute the routing counts](#recompute-the-routing-counts) and check the names against the handler |
| Editor behaviour | `unreal-plugin/Source/BiomeMCP/Private/`, `Public/` | [Copy the change into the bundled project](#plugin-build), build it, restart the editor, send a framed command with `args` (`uebiome call <cmd> --args '{"args": {...}}'`), read the value back |
| Wire constant | `dsl/protocol.biome` | Regenerate; `server/tests/test_bridge.py`, `test_constants.py` |
| Bridge, CLI or server | `server/src/unreal_mcp/` | Tests below. A catalog listing does not prove that a call works |
| Generator | `dsl/biome.project`, `dsl/generate.py`, `generate_protocol.py`, `generate_settings.py` | `server/tests/test_dsl_codegen.py`, which needs the generator |
| Documentation site | `docs/`, `mkdocs.yml` | Documentation build below |

## Tests

Run them in a copy: some tests run the generator without `--check`, so with the generator available they write into the tree. From the repository root:

```sh
T="$(mktemp -d)"
cp -R . "$T/repo"
cd "$T/repo"
uv venv --seed -p 3.12 .venv
.venv/bin/pip install "biome-mcp @ git+https://github.com/german-krasnikov/biome-mcp.git"
.venv/bin/pip install "biome-editor-core @ git+https://github.com/german-krasnikov/biome-game-engine-core-mcp.git" pytest pytest-asyncio
.venv/bin/pip install -e server
(cd server && PATH="$PWD/../.venv/bin:$PATH" ../.venv/bin/python -m pytest tests -q)
```

Some tests start `python`, so the block puts the virtual environment on `PATH`. With public packages only, the result is **14 failed, 289 passed**. All 14 stop at `No module named 'product_codegen'`, the generator module from a sibling checkout.

The tests cover framing and connection against a mock server, the handwritten wrappers and adapters against mocks, and the generated tables. They do not check the arguments on the wire against the plugin, or the live router.

## Lint

```sh
uvx ruff check server/src/ --config server/pyproject.toml
```

One error at this commit: `F841`, unused `tool` in `server/src/unreal_mcp/cli.py`.

## Generator

```sh
python3 dsl/generate.py --check
python3 dsl/generate.py --native --check
```

Both need more than a public checkout:

- A sibling `../biome-game-engine-core-mcp`, whose `dsl/product_codegen.py` provides `run_project`, `read_tool_catalog`, `emit` and `content_lock`. The `CONSTRUCTS ... AT` line in `dsl/biome.project` pins the constructs, not this module.
- A DSL compiler that is not public, at the `TOOLCHAIN` revision in `dsl/biome.project`, and Node.js.

`--native` has the same needs and checks only the outputs that `generate.py` writes itself. `dsl/content-lock.json` is one of them and is not committed. Without `--check` the generator rewrites files, so read the diff. It does not update the bundled project's plugin.

## CI

`.github/workflows/ci-python.yml` runs three jobs. All fail on `master` at this commit:

| Job | Cause |
| --- | --- |
| Lint | The `F841` above |
| Tests | No sibling checkout, so `product_codegen` is missing |
| DSL freshness | The same missing module |

`.github/workflows/pages.yml` is separate and builds the documentation.

## Plugin build

The macOS command is in the [setup guide](../docs/setup.md). Build the bundled `uetestproject`. It has not been verified from a fresh clone. Windows and Linux steps are not documented.

To carry a handwritten plugin change into the bundled copy without the broken generated file:

```sh
rsync -a --exclude Generated unreal-plugin/Source/ uetestproject/Plugins/BiomeMCP/Source/
```

It does not delete removed files or copy `BiomeMCP.uplugin`. Handwritten files in both copies must stay identical: `diff -rq -x Generated unreal-plugin/Source uetestproject/Plugins/BiomeMCP/Source` prints nothing. Do not use `scripts/sync_plugin.sh` while `ToolHandlers.g.h` is missing.

## Documentation build

In a virtual environment with `mkdocs-material==9.7.6`:

```sh
bash .github/scripts/build-pages.sh "$(mktemp -d)/site"
```

It builds `docs/` with `--strict`. `README.md` and `AI/` are not part of the site.

## Traps

- `uv sync` fails. On a plain clone the `../../biome-mcp` path does not exist; with sibling checkouts it conflicts with the Git dependency of `biome-editor-core`. Use `--no-deps` for the catalog, `pip` for tests.
- `ping` is answered on the socket thread. It passes while the game thread is blocked and proves nothing about routing. `get_version` crosses both.
- The limitations in `CHANGELOG.md` describe an earlier state. Trust the source.

## Recompute the routing counts

From the repository root. It reads files and connects to nothing:

```sh
python3 - <<'PY'
import pathlib, re

ns = {}
exec(pathlib.Path("server/src/unreal_mcp/tools/_generated_catalog.py").read_text(), ns)
router = pathlib.Path("unreal-plugin/Source/BiomeMCP/Private/CommandRouter.cpp").read_text()
catalog = set(ns["TOOL_CATALOG"])
routed = set(re.findall(r'Cmd == TEXT\("(\w+)"\)', router))
print(len(catalog), len(catalog & routed), len(catalog - routed))
print(*sorted(catalog - routed), sep="\n")
PY
```

The first line is `107 57 50`.

## Recording evidence

Record the revision, the UE version, the port and the route you actually used (framed TCP, CLI or MCP). Use the bundled project, run each actor-creating step once per level, and keep the level unsaved. The [recorded run](../docs/claude-code.md) and its [data](../docs/assets/claude-code-capture.json) are the current example. Do not present a catalog listing or a `ping` as proof that a tool works.
