"""Copy only owned test sources into a fresh, disposable Unreal project."""

import argparse
import json
import shutil
import socket
from pathlib import Path

HERE = Path(__file__).resolve().parent


def prepare_project(repo: Path, project: Path, port: int) -> Path:
    source = repo / "uetestproject"
    for directory in ("Config", "Source"):
        shutil.copytree(source / directory, project / directory)
    (project / "Content").mkdir()
    descriptor = project / "uetestproject.uproject"
    info = json.loads((source / descriptor.name).read_text())
    info["Plugins"].extend([
        {"Name": "Niagara", "Enabled": True},
        {"Name": "PythonScriptPlugin", "Enabled": False},
    ])
    descriptor.write_text(json.dumps(info, indent=2) + "\n")

    plugin = project / "Plugins" / "BiomeMCP"
    canonical = repo / "unreal-plugin"
    shutil.copytree(canonical / "Source", plugin / "Source")
    shutil.copyfile(canonical / "BiomeMCP.uplugin", plugin / "BiomeMCP.uplugin")
    module = project / "Source" / "uetestproject"
    shutil.copyfile(HERE / "NiagaraFixture.cpp", module / "NiagaraFixture.cpp")
    build_rules = module / "uetestproject.Build.cs"
    rules = build_rules.read_text()
    insertion = rules.index("PrivateDependencyModuleNames.AddRange")
    build_rules.write_text(
        rules[:insertion] + 'if (Target.bBuildEditor)\n\t\t\t'
        'PrivateDependencyModuleNames.AddRange(new[] { "UnrealEd", "AssetRegistry", '
        '"Json", "Niagara" });\n\t\t' + rules[insertion:]
    )
    (project / "Config" / "DefaultBiomeMCP.ini").write_text(
        f"[/Script/BiomeMCP.BiomeMCPSettings]\nPort={port}\nbEnableVFX=True\nbEnableConsole=True\n"
    )
    fixture = {"fixture": "biome-niagara-acceptance", "port": port}
    (project / "niagara-fixture.json").write_text(json.dumps(fixture) + "\n")
    return descriptor


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    project.mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    print(prepare_project(args.repo.resolve(), project, port))


if __name__ == "__main__":
    main()
