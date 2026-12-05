# Claude Code running the CLI

Task 1 reads the local Unreal catalog. Tasks 2–5 use the checked-in Python probe over direct TCP against the bundled test project running in Unreal Engine 5.8.4. They do not use Unreal MCP stdio.

![Replay of five real Claude Code Bash calls and their recorded standard output.](assets/readme-claude-code.svg)

This replay comes from a Claude Code 2.1.337 `-p --output-format stream-json` session, not the illustrative Claude Desktop-style demo. Each Bash invocation and its standard output are reproduced below. Session identifiers, account information, and assistant narration are omitted. Replay timings are edited for readability.

<details>
<summary>Reproduce the session</summary>
<p>Use Python 3.11 or later and the disposable Unreal test project. Put this checkout in a temporary directory named biome-unreal-mcp/ and start Claude Code from an empty sibling directory. Follow the editor setup and catalog installation. The first command uses the server/.venv created by that setup. Wait for the editor to finish opening before the live reads. If the editor log reports a port other than 9800, use that port instead.</p>
<p>Sign in to Claude Code. Use print mode with <code>--verbose --output-format stream-json --tools Bash --strict-mcp-config --no-session-persistence</code>. Allow only the five exact commands in the temporary fixture. Ask Claude to issue each command once, as a separate Bash call, then inspect the resulting tool output. The same commands also run directly in a terminal.</p>
</details>

[Download the sanitized Bash and stdout events](assets/claude-code-capture.json).

## 1. Find the scene read and listener probe

<details>
<summary>Recorded Bash command and stdout</summary>
<pre><code>../biome-unreal-mcp/server/.venv/bin/unreal-biome-mcp list | grep -E &#x27;get_scene_tree|ping&#x27;</code></pre>
<pre><code>  get_scene_tree                 [SCENE] RO
  ping                           [SYSTEM] RO</code></pre>
</details>

## 2. Check the running plugin listener

<details>
<summary>Recorded Bash command and stdout</summary>
<pre><code>python3 ../biome-unreal-mcp/docs/editor-probe.py ping --port 9800</code></pre>
<pre><code>pong</code></pre>
</details>

## 3. Identify the editor and project

<details>
<summary>Recorded Bash command and stdout</summary>
<pre><code>python3 ../biome-unreal-mcp/docs/editor-probe.py get_version --port 9800</code></pre>
<pre><code>engine:5.8.4-58902052+++UE5+Release-5.8 project:uetestproject</code></pre>
</details>

## 4. Read the active world summary

<details>
<summary>Recorded Bash command and stdout</summary>
<pre><code>python3 ../biome-unreal-mcp/docs/editor-probe.py get_world_info --port 9800</code></pre>
<pre><code>World:Untitled_1 Actors:145 Levels:1</code></pre>
</details>

## 5. Read a sample of the active scene

<details>
<summary>Recorded Bash command and stdout</summary>
<pre><code>python3 ../biome-unreal-mcp/docs/editor-probe.py get_scene_tree --port 9800 | sed -n &#x27;1,4p&#x27;</code></pre>
<pre><code>Label:WorldSettings-1 Class:WorldSettings
Label:Brush Class:Brush
Label:WorldDataLayers-1 Class:WorldDataLayers
Label:BuoyancyManager0 Class:BuoyancyManager</code></pre>
</details>
