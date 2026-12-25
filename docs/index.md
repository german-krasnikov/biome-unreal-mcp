# Unreal Biome MCP

Unreal Biome MCP is an experimental automation project for the Unreal Engine
5 Editor. An editor plugin runs commands for levels, actors, Blueprints, assets,
and Play In Editor. Scripts send them directly. A Python package offers them to
MCP clients and in the terminal.

## List tools without Unreal Editor

You need Git and
[uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
git clone https://github.com/german-krasnikov/biome-unreal-mcp.git
cd biome-unreal-mcp/server
uv sync --locked
uv run --locked uebiome list
```

The last line is `Shows 107 tools. Use --ns, --effect, --grep to narrow.` This
only reads the local catalog. It does not start the MCP server or connect to the
editor.

!!! warning "Place actors by script, not through MCP"
    MCP clients reach the plugin, but `create_node`, `duplicate_node`,
    `set_world_transform`, `set_position`, `set_rotation` and `set_scale` report
    success and do the wrong thing. See the
    [limitations](setup.md#current-limitations).

## Continue

- [Build the editor plugin and check the loopback connection](setup.md)
- [Connect an MCP client](setup.md#connect-an-mcp-client)
- [Browse the generated tool catalog](tools.md)
- [Play the Unreal browser demos](https://german-krasnikov.github.io/biome-html/unreal/),
  which do not run the editor plugin.
