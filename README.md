# Unreal Biome MCP

Automate the Unreal Engine 5 Editor from the terminal with a native C++ plugin.

## Watch the recorded examples

The captures use the offline catalog and a live Unreal Editor over native TCP, not MCP stdio.

**Claude Code → Bash → CLI** · Captured Bash calls and their actual standard output.

![Replay of five real Claude Code Bash calls and their recorded standard output.](docs/assets/readme-claude-code.svg)

**Claude Desktop-style replay** · An illustration using recorded terminal results, not a live Claude conversation or MCP session.

![Illustrative Claude Desktop-style replay of five recorded terminal results.](docs/assets/readme-mcp.svg)

**System shell walkthrough** · The Unreal CLI has no built-in REPL. The walkthrough starts with offline catalog discovery, then reads a live editor over direct TCP, not MCP stdio.

![Animated terminal showing the commands and recorded output for five tasks.](docs/assets/readme-cli.svg)

[Read the Claude Code commands and outputs](docs/claude-code.md).

[Read the copyable commands and results](docs/cli-gallery.md)

<details>
<summary>How to reproduce the replay</summary>

Run the gallery commands through an independently configured terminal connector, or run them in your terminal and paste the results into Claude.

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
uv run --no-sync unreal-biome-mcp list | grep -E 'get_scene_tree|ping'
```

```text
  get_scene_tree                 [SCENE] RO
  ping                           [SYSTEM] RO
```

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
