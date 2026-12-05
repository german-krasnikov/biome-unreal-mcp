# BiomeMCP test project plugin

This directory contains a build copy of the canonical
[Unreal plugin](../../../unreal-plugin/). Unreal Build Tool does not follow
source symlinks reliably across platforms, so the bundled test project
uses its own copy of `Source/` and `BiomeMCP.uplugin`.

Edit the canonical plugin, not this copy. From the repository root on macOS,
run `./scripts/sync_plugin.sh --no-restart` to copy the files and rebuild the
test project with Unreal Build Tool. Set `UNREAL_ENGINE_ROOT` if Unreal Engine
5.8 is installed outside the script's default location. Without
`--no-restart`, the script also restarts the test Editor and checks its
loopback connection. See the [editor setup guide](../../../docs/setup.md)
for the standalone health check.

`Binaries/` and `Intermediate/` are ignored build artifacts.
