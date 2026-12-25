# Developer requests with Claude Code

These requests edit an unsaved camera-blocking fixture in a disposable Unreal Engine 5.8.4 project. The tool reaches the editor plugin over native TCP, not MCP stdio.

Recorded for commit `172ab0c` of December 5, 2026. The plugin has changed since. The commands on this page are current.

The start page film leaves out request 1 and shortens request 3. The curtain, microphone, stool, dotted lines, floor dial, darkness and light effect are drawn. The script checks label, class and location; it reports rotation without checking it.

![Replay of natural-language requests and verification results from five Claude Code runs.](assets/claude-code-terminal.svg)

Each short English request was sent to Claude Code 2.1.337. The outcomes summarize actual tool output. The visual replay is edited for clarity and pacing. The separate Desktop-style reel illustrates the same tasks without claiming a recorded Desktop session or native Desktop integration.

<details>
<summary>Reproduce the fixture and inspect the capture</summary>
<p>Use the bundled disposable uetestproject, not a working project. Build and launch the editor plugin from this checkout, then run the five examples in order from the repository root. Start in a fresh unsaved scene without the demo actors. Do not save the level. Change the probe port if the editor chose a non-default port.</p>
<p>The capture used print mode with a five-task command allowlist and no other tools exposed. The replay shows the requests and observed outcomes, not the underlying commands.</p>
</details>

[Download the sanitized records](assets/claude-code-capture.json) or [open the terminal gallery](cli-gallery.md).

[Build and launch the disposable editor project](setup.md#check-the-editor-plugin).

## 1. Add a marker for the opening shot.

Added a TargetPoint for the opening shot and verified it at the origin.

<details>
<summary>Recorded command and tool output</summary>
<pre><code>python3 docs/scene-workflow.py start</code></pre>
<pre><code>Label:Biome_Demo_ShotStart Class:TargetPoint Loc:0.0,0.0,0.0 Rot:0.0,0.0,-0.0 Scale:1.00,1.00,1.00</code></pre>
</details>

## 2. Move the opening shot off-center and turn it toward the stage.

Moved the opening marker to (150, −100, 120) cm and rotated it 45° toward the stage.

<details>
<summary>Recorded command and tool output</summary>
<pre><code>python3 docs/scene-workflow.py place</code></pre>
<pre><code>Label:Biome_Demo_ShotStart Class:TargetPoint Loc:150.0,-100.0,120.0 Rot:0.0,45.0,-0.0 Scale:1.00,1.00,1.00</code></pre>
</details>

## 3. Add an exit marker across the stage from the opening shot.

Added a second TargetPoint across the stage at (450, 100, 120) cm.

<details>
<summary>Recorded command and tool output</summary>
<pre><code>python3 docs/scene-workflow.py exit</code></pre>
<pre><code>Label:Biome_Demo_ShotExit Class:TargetPoint Loc:450.0,100.0,120.0 Rot:0.0,45.0,-0.0 Scale:1.00,1.00,1.00</code></pre>
</details>

## 4. Place a point light above the middle of the stage.

Placed a PointLight above center stage at (300, 0, 280) cm.

<details>
<summary>Recorded command and tool output</summary>
<pre><code>python3 docs/scene-workflow.py light</code></pre>
<pre><code>Label:Biome_Demo_StageLight Class:PointLight Loc:300.0,0.0,280.0 Rot:0.0,0.0,-0.0 Scale:1.00,1.00,1.00</code></pre>
</details>

## 5. Check the two camera marks and the light before I save.

Verified both camera marks and the stage light. The level was not saved.

<details>
<summary>Recorded command and tool output</summary>
<pre><code>python3 docs/scene-workflow.py review</code></pre>
<pre><code>Label:Biome_Demo_ShotStart Class:TargetPoint Loc:150.0,-100.0,120.0 Rot:0.0,45.0,-0.0 Scale:1.00,1.00,1.00
Label:Biome_Demo_ShotExit Class:TargetPoint Loc:450.0,100.0,120.0 Rot:0.0,45.0,-0.0 Scale:1.00,1.00,1.00
Label:Biome_Demo_StageLight Class:PointLight Loc:300.0,0.0,280.0 Rot:0.0,0.0,-0.0 Scale:1.00,1.00,1.00
3/3 staged actors verified. The demo did not save the level.</code></pre>
</details>
