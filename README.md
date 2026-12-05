# Unreal Biome MCP

Block shots in Unreal Engine 5 with camera marks and lights, then read back the editor state before saving.

## Watch the recorded examples

These requests edit an unsaved camera-blocking fixture in a disposable Unreal Engine 5.8.4 project. The tool reaches the editor plugin over native TCP, not MCP stdio.

**Claude Code** · Five short developer requests and the results observed in real tool runs.

![Replay of five developer requests and their observed results.](docs/assets/claude-code-terminal.svg)

**Claude Desktop-style replay** · An illustrative conversation using the same observed results, not a recorded Desktop or native MCP session.

![Illustrative Claude Desktop conversations showing the same requests and outcomes.](docs/assets/readme-mcp.svg)

**System shell walkthrough** · The Unreal CLI has no built-in REPL. The walkthrough starts with offline catalog discovery, then reads a live editor over direct TCP, not MCP stdio.

![Animated terminal showing the commands and recorded output for five tasks.](docs/assets/readme-cli.svg)

[Read the Claude Code commands and outputs](docs/claude-code.md).

[Read the copyable commands and results](docs/cli-gallery.md)

<details>
<summary>How to reproduce the replay</summary>

Ask the questions in the capture page. To reproduce the results from Desktop, use a separately configured fixture connector or attach the recorded evidence. The illustration does not imply a built-in Desktop integration.

</details>

## First result: list the tools without Unreal Editor

The Python MCP server exposes a generated tool catalog. The C++ plugin handles editor commands for levels, actors, Blueprints, assets, and Play In Editor.

From a clean checkout, use Git, Python 3.11+, and
[uv](https://docs.astral.sh/uv/getting-started/installation/) to run the catalog
CLI. This example does not need Unreal Engine or the sibling repositories.

<details>
<summary>Prepare the offline CLI</summary>

```sh
git clone https://github.com/german-krasnikov/biome-unreal-mcp.git
cd biome-unreal-mcp/server
uv venv
uv pip install --no-deps -e .
```

</details>

From `server/`:

```sh
uv run --no-sync uebiome list | grep -E 'get_scene_tree|ping'
```

```text
  get_scene_tree                 [SCENE] RO
  ping                           [SYSTEM] RO
```

`uebiome` is the short command name. The existing `unreal-biome-mcp` and `ubiome-ue` names still run the same CLI.

`RO` means read-only. The command reads the local catalog without starting the
MCP server or connecting to the editor. `--no-deps` and `--no-sync` intentionally
bypass dependency resolution for this catalog-only example.

> [!IMPORTANT]
> There is no working end-to-end MCP client setup on the default branch. The
> server registers the generated tools, but its stdio entry point does not
> connect the TCP bridge. A tool can therefore be listed without being callable
> from an MCP client. The normal `uv sync` path can also fail with conflicting
> `biome-mcp` sources. See [current limitations](docs/setup.md#current-limitations).

## Try the editor plugin

The checked-in test project targets **Unreal Engine 5.8**. Build and enable
`BiomeMCP` in an Unreal C++ project, open the editor, and check its reported
loopback port. The [editor setup guide](docs/setup.md) includes the macOS build
command and a direct TCP health check that expects `pong`. This checks the
plugin separately from MCP. There are no packaged GitHub releases.

## What is in the catalog

- Read a level's actor hierarchy with `get_scene_tree` or look up a Blueprint
  with `get_bp`.
- Edit actors, components and materials, or work with Niagara and Level
  Sequences.
- Request Play In Editor, read the editor log, or capture a viewport.

Browse the [generated catalog](docs/tools.md) for tool names, effects and
summaries. The catalog describes interfaces, not an end-to-end test result.

## Browser demo

Play [Blueprint Sandbox](https://german-krasnikov.github.io/biome-html/unreal/unreal.html)
or open the [Unreal demo gallery](https://german-krasnikov.github.io/biome-html/unreal/).
These browser builds do not run the editor plugin or verify MCP connectivity.

## Development

[Published documentation](https://german-krasnikov.github.io/biome-unreal-mcp/) ·
[Editor setup, architecture and development checks](docs/setup.md) ·
[Tool catalog](docs/tools.md) · [Changelog](CHANGELOG.md) ·
[Python CI](https://github.com/german-krasnikov/biome-unreal-mcp/actions/workflows/ci-python.yml)

[Maintainer guide](AI/README.md)

## License

The first-party code and documentation are licensed under the [MIT License](LICENSE).

The Unreal test project includes template files with separate Epic Games
copyright notices. Those files are not covered by the MIT License.
