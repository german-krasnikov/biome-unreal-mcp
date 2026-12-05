# Live Niagara acceptance

Run the fixture against an isolated UE 5.8 project. The project path must be new.

```sh
ENGINE='/Users/Shared/Epic Games/UE_5.8'
PROJECT="$(mktemp -d)/niagara-test"
python3 server/tests/live_niagara/prepare.py --repo "$PWD" --project "$PROJECT"
"$ENGINE/Engine/Build/BatchFiles/Mac/Build.sh" uetestprojectEditor Mac Development \
  "-Project=$PROJECT/uetestproject.uproject" -WaitMutex -NoUBA -NoHotReloadFromIDE
server/.venv/bin/python server/tests/live_niagara/run.py --engine "$ENGINE" --project "$PROJECT"
```

If the editor stalls on its filesystem cache, add `--ddc NoShared` to the final command.

The fixture copies the bundled FountainLightweight asset into its own project and adds five
typed user parameters. A test-only console command writes a snapshot of the component's actual
state and override types. The test compares those snapshots with MCP writes, including a write
addressed by actor GUID, and checks that invalid operations return `isError` without changing
the native state. The null-RHI editor run checks component state and leaves the rendered
appearance outside its scope.

The naming checks compare `get_actor` and `describe_node`, verify the actor label by
GUID after a public MCP rename and CLI restore, and verify that retired names in single
calls and mixed batches leave the label unchanged.
