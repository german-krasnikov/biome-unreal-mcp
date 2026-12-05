# Five terminal tasks

## Watch the recorded tasks

**Claude Code** · Five short developer requests and the results observed in real tool runs.

![Replay of five developer requests and their observed results.](assets/claude-code-terminal.svg)

**Claude Desktop-style replay** · An illustrative conversation using the same observed results, not a recorded Desktop or native MCP session.

![Illustrative Claude Desktop conversations showing the same requests and outcomes.](assets/readme-mcp.svg)

**System shell walkthrough** · The Unreal CLI has no built-in REPL. The walkthrough starts with offline catalog discovery, then reads a live editor over direct TCP, not MCP stdio.

![Animated terminal showing five commands and their recorded output.](assets/readme-cli.svg)

[Read the Claude Code commands and outputs](claude-code.md). Each terminal task also includes copyable commands and output below.

The first command reads the offline catalog. The remaining commands use the gallery's [read-only Python TCP probe](editor-probe.py) against a real Unreal Engine 5.8 editor running the bundled `uetestproject`. They do not go through MCP stdio, which does not establish a working editor connection on this branch. See [current limitations](setup.md#current-limitations).

From the repository root, follow the [editor build and launch guide](setup.md#check-the-editor-plugin). Then prepare the catalog CLI from the same checkout. The live probe uses only the Python standard library.

<details>
<summary>Prepare the example environment</summary>
<pre><code>cd server
uv venv
uv pip install --no-deps -e .</code></pre>
</details>

Use Git, Python 3.11 or later, and [uv](https://docs.astral.sh/uv/). Wait for the editor to finish opening the test project before running the live reads. Run the live commands from `server/` and replace port `9800` with the listener port from your editor log if it differs. Version strings and world details vary by project and editor build.

`uebiome`, `unreal-biome-mcp`, and `ubiome-ue` are entry points for the same CLI. None exposes a `shell` subcommand. Use its one-shot `list` command for offline discovery and the read-only TCP probe below for a live editor.

## 1. Find the scene read and listener probe

Filter the installed catalog down to two read-only entries. No editor is needed.

<details>
<summary>Command and recorded output</summary>
<pre><code>uv run --no-sync uebiome list | grep -E &#x27;get_scene_tree|ping&#x27;</code></pre>
<pre><code>  get_scene_tree                 [SCENE] RO
  ping                           [SYSTEM] RO</code></pre>
</details>


## 2. Check the running plugin listener

Confirm that the direct TCP listener is answering.

<details>
<summary>Command and recorded output</summary>
<pre><code>python3 ../docs/editor-probe.py ping --port 9800</code></pre>
<pre><code>pong</code></pre>
</details>


## 3. Identify the editor and project

Check which engine build and project are responding on that port.

<details>
<summary>Command and recorded output</summary>
<pre><code>python3 ../docs/editor-probe.py get_version --port 9800</code></pre>
<pre><code>engine:5.8.4-58902052+++UE5+Release-5.8 project:uetestproject</code></pre>
</details>


## 4. Read the active world summary

Use world metadata to confirm the loaded level and actor count before inspecting scene contents.

<details>
<summary>Command and recorded output</summary>
<pre><code>python3 ../docs/editor-probe.py get_world_info --port 9800</code></pre>
<pre><code>World:Untitled_1 Actors:145 Levels:1</code></pre>
</details>


## 5. Read a sample of the active scene

Print the first four actor records from the test project’s current scene. This prints only the first four rows of the successful result.

<details>
<summary>Command and recorded output</summary>
<pre><code>python3 ../docs/editor-probe.py get_scene_tree --port 9800 | sed -n &#x27;1,4p&#x27;</code></pre>
<pre><code>Label:WorldSettings-1 Class:WorldSettings
Label:Brush Class:Brush
Label:WorldDataLayers-1 Class:WorldDataLayers
Label:BuoyancyManager0 Class:BuoyancyManager</code></pre>
</details>
