# Editor setup and development

For a no-editor first run, start with the [catalog CLI](index.md#list-tools-without-unreal-editor).

## Check the editor plugin

Use Unreal Engine 5.8 (the version declared by the test project) and the
platform's Unreal C++ build toolchain. The command below is for macOS. The
standalone health check runs with `python3` and needs no packages.

1. Use the bundled
   [`uetestproject/`](https://github.com/german-krasnikov/biome-unreal-mcp/tree/master/uetestproject).
   It has a copy of the plugin, already enabled. Do not copy the standalone
   [`unreal-plugin/`](https://github.com/german-krasnikov/biome-unreal-mcp/tree/master/unreal-plugin)
   folder into your own project: its source includes `ToolHandlers.g.h`, and
   that header is missing from the repository.
2. Build the project's Editor target. On macOS, for the bundled test project
   and with `UNREAL_ENGINE_ROOT` pointing to your UE 5.8 installation:

   ```bash
   "$UNREAL_ENGINE_ROOT/Engine/Build/BatchFiles/RunUBT.sh" uetestprojectEditor Mac Development \
     -Project="$(pwd -P)/uetestproject/uetestproject.uproject" -NoUBA
   ```

3. Open the project in Unreal Editor, enable **BiomeMCP** if needed, and restart
   the editor if prompted. Look for `[BiomeMCP]` in the Output Log. The default
   TCP port is `9800`. Use the actual port from the log if the plugin picked
   another one.

   On Apple Silicon, use a native Editor when loading an arm64 build. If you
   launch a universal Editor from a Rosetta shell, prefix its executable with
   `/usr/bin/arch -arm64`. The build command above resolves the physical
   project path so macOS can find the built libraries even from a checkout
   reached through a symlink.
4. Send a framed `ping` directly to the running plugin. Change the port below
   if needed. This example uses only Python's standard library.

   ```bash
   python3 - 9800 <<'PY'
   import json
   import socket
   import struct
   import sys

   request = json.dumps({"id": "quick-check", "cmd": "ping"}).encode("utf-8")
   with socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=5) as conn:
       conn.sendall(struct.pack(">I", len(request)) + request)
       with conn.makefile("rb") as stream:
           size = struct.unpack(">I", stream.read(4))[0]
           reply = json.loads(stream.read(size))

   if not reply.get("ok") or reply.get("data") != "pong":
       raise SystemExit(f"Unexpected plugin reply: {reply}")
   print(reply["data"])
   PY
   ```

   Expected output is `pong`. This verifies the editor listener, not the stdio
   MCP server.

## Architecture

The path that works today is a local script, such as
[`scene-workflow.py`](scene-workflow.py) → loopback TCP → C++ editor plugin.
The script opens the connection itself.

The intended MCP path is MCP client → Python stdio server → loopback TCP → C++
editor plugin. On the TCP leg, each UTF-8 JSON message is prefixed by a
four-byte big-endian length. Socket workers handle `ping` directly. Other
commands are queued for the game thread.

The plugin tries port `9800` first by default and scans for an available port
if needed. The Python bridge reads `UNREAL_MCP_HOST` (default `127.0.0.1`),
`UNREAL_MCP_PORT` (default `9800`), and
`UNREAL_MCP_CONNECT_TIMEOUT` (default 5 seconds). It does not discover the
fallback port automatically.

## Current limitations

- [The stdio entry point](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/server/src/unreal_mcp/server.py) calls
  `register_all()`. The generated wrappers call `bridge.send()` without first
  connecting that bridge. Do not treat successful tool discovery as a live
  connection or configure a client expecting these tool calls to work.
- The Python bridge sends tool arguments beside `cmd`, but the plugin reads them
  from an `args` object. `uebiome call` therefore loses its arguments. The
  scripts in this folder send `args` correctly.
- The editor plugin answers 57 of the 107 tools in the catalog. The other 50
  return `Unknown command`.
- The [server manifest](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/server/pyproject.toml) refers to a sibling
  `biome-mcp` checkout and to `biome-game-engine-core-mcp` for the optional
  `core` extra. With the current public sibling checkouts, `uv sync` reports a
  conflict between the local `biome-mcp` path and the Git dependency declared
  by `biome-editor-core`. The catalog-only setup skips this resolution.
- The CLI's `doctor` calls a missing `doctor.run_checks()` and raises
  `AttributeError`. Use the direct plugin check above. The
  `python -m unreal_mcp.doctor` module, if its dependencies are installed,
  checks a TCP connection but does not execute an MCP tool.
- [Python CI](https://github.com/german-krasnikov/biome-unreal-mcp/actions/workflows/ci-python.yml)
  runs lint, Python tests, and DSL freshness checks. Check the linked workflow
  for the branch's current status.

## Generated sources

The catalog originates in [`dsl/unreal-tools.biome`](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/dsl/unreal-tools.biome).
The [generator](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/dsl/generate.py) needs Python, Node.js 22+ with npm, a sibling
checkout of [biome-game-engine-core-mcp](https://github.com/german-krasnikov/biome-game-engine-core-mcp)
(shared generator and constructs), and a DSL compiler that is not public.
A public checkout alone therefore cannot run the generator. The full check
requires the `TOOLCHAIN` revision declared in
[`dsl/biome.project`](https://github.com/german-krasnikov/biome-unreal-mcp/blob/master/dsl/biome.project). Maintainers build the compiler with
`npm ci && npm run build` from its `implementations/typescript` directory.
The shared core checkout must contain `dsl/product_codegen.py`. The
`CONSTRUCTS … AT` revision pins the constructs, not the checkout for the
Python generator. With those dependencies in place, run from the
Unreal repository root:

```bash
python3 dsl/generate.py --check
```

`python3 dsl/generate.py --native --check` checks the native outputs only,
but still uses the DSL compiler to read the tool catalog. Do not edit
generated output by hand.
