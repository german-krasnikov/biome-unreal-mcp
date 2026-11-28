# BiomeMCP Plugin — Test Project Copy

This `Source/` directory is a **build copy** of `unreal-plugin/Source/`.

It is intentionally duplicated here because Unreal Build Tool (UBT) cannot
follow symlinks reliably across platforms. The canonical source lives in
`unreal-plugin/`; this copy is kept in sync via `scripts/sync_plugin.sh`.

**Do not edit files here directly.** Make changes in `unreal-plugin/` and
run `sync_plugin.sh` to propagate them.

`Binaries/` and `Intermediate/` are build artifacts and are gitignored.
