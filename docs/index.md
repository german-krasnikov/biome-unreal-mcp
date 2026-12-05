# Unreal Biome MCP

Unreal Biome MCP is an experimental automation project for the Unreal Engine
5 Editor. A Python MCP server advertises a generated tool catalog, and an
editor plugin implements commands for levels, actors, Blueprints, assets,
and Play In Editor.

## List tools without Unreal Editor

From a clean checkout, use Git, Python 3.11 or newer, and
[uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
git clone https://github.com/german-krasnikov/biome-unreal-mcp.git
cd biome-unreal-mcp/server
uv venv
uv pip install --no-deps -e .
uv run --no-sync unreal-biome-mcp list
```

Look for `get_scene_tree` in the `[SCENE]` category and `ping` in
`[SYSTEM]`. Both are marked `RO` for read-only. This only reads the local
catalog. It does not start the MCP server or connect to the editor.

!!! warning "The default branch is not a working MCP client integration"
    The stdio entry point registers tools but does not connect the bridge.
    To test a real connection to the plugin, use the direct TCP check in
    [Editor setup](setup.md). See the [limitations](setup.md#current-limitations)
    before attempting a full server setup.

## Continue

- [Build the editor plugin and check the loopback connection](setup.md)
- [Browse the generated tool catalog](tools.md)
- [Play the Unreal browser demos](https://german-krasnikov.github.io/biome-html/unreal/),
  which do not run the editor plugin.
