# Maintaining the Unreal editor adapter

Choose the check that exercises the part you change. This checkout has separate paths for catalog discovery, the native editor listener and MCP tool execution.

| Change | Source | Verification |
| --- | --- | --- |
| Tool name, parameters or effects | [DSL tool declarations](../dsl/unreal-tools.biome) and [generation manifest](../dsl/biome.project) | Run the [generation check](../docs/setup.md#generated-sources) with the pinned compiler and required sibling checkouts. Inspect the generated Python, C++ and [catalog](../docs/tools.md) together. |
| Editor behavior or message handling | [Plugin sources](../unreal-plugin/Source/BiomeMCP/Private) | Rebuild the test project's Editor target with the same plugin sources. Start the editor and use the framed TCP probe in the [setup guide](../docs/setup.md#check-the-editor-plugin). A successful ping establishes that the listener answers. Exercise the changed command for behavioral evidence. |
| Python dispatch or MCP connection | [Bridge](../server/src/unreal_mcp/bridge), [server entry point](../server/src/unreal_mcp/server.py) and [CLI](../server/src/unreal_mcp/cli.py) | Use the [offline catalog example](../README.md#first-result-list-the-tools-without-unreal-editor) for discovery. For an end-to-end claim, call a real editor tool through the client and check its result against editor state. |

The `uebiome`, `unreal-biome-mcp`, and `ubiome-ue` command names share the same CLI entry point. Check aliases against the installed package before updating command examples.

The distributable plugin lives under `unreal-plugin/`. The [sync script](../scripts/sync_plugin.sh) copies its source, descriptor and license to the configured test project and builds it. By default it also restarts the test editor. Use `--no-restart` to build without restarting it, and check the target project before syncing.

When recording a result, include the revision, UE version, chosen port and the route you actually exercised. The [current limitations](../docs/setup.md#current-limitations) explain why an offline catalog or a direct TCP success can coexist with a failing stdio call on this branch.
