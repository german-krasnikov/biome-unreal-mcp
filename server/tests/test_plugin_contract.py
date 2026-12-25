"""The plugin has to read the arguments that the catalog offers, by the same names. No Unreal needed."""

import re
from pathlib import Path

from unreal_mcp.tools._generated_catalog import TOOL_CATALOG

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "unreal-plugin" / "Source"
COMMANDS = PLUGIN / "BiomeMCP" / "Private" / "Commands"

# These commands pass their arguments to functions in the same file.
READ_BY_HELPERS = {
    "get_scene_tree": "SceneTreeRead.cpp",
    "get_niagara": "VFXCommands.cpp",
    "set_niagara_param": "VFXCommands.cpp",
    "play_niagara": "VFXCommands.cpp",
    "stop_niagara": "VFXCommands.cpp",
}
# Offered by the catalog and ignored by the plugin. Repair one, then remove it here.
IGNORED = {
    ("add_track", "target"),
    ("create_asset", "factory"),
    ("get_component", "compress"),
    ("get_test_run", "run_id"),
    ("play_timeline", "from_time"),
    ("run_tests", "mode"),
    ("run_tests_wait", "mode"),
    ("stop_timeline", "path"),
    ("sync_compilation", "timeout"),
}


def _handlers() -> dict[str, str]:
    """The source of each `if (Cmd == TEXT("..."))` branch, by command name."""
    branches: dict[str, str] = {}
    for path in COMMANDS.glob("*.cpp"):
        pieces = re.split(r'(?m)^    if \((Cmd == TEXT\("\w+"\)(?: \|\| Cmd == TEXT\("\w+"\))*)\)', path.read_text())
        for condition, body in zip(pieces[1::2], pieces[2::2], strict=True):
            for command in re.findall(r'TEXT\("(\w+)"\)', condition):
                branches[command] = branches.get(command, "") + body
    # The batch handler serves one command and does not compare its name.
    branches["batch"] = (COMMANDS / "BatchCommands.cpp").read_text()
    for command, file in READ_BY_HELPERS.items():
        branches[command] += (COMMANDS / file).read_text()
    return branches


def test_plugin_reads_every_catalog_argument():
    handlers = _handlers()
    unread = {
        (name, argument["name"])
        for name, tool in TOOL_CATALOG.items()
        for argument in tool["args"]
        if f'TEXT("{argument["name"]}")' not in handlers[tool["wire_command"]]
    }
    assert unread == IGNORED


def test_both_plugin_copies_have_the_same_source():
    bundled = ROOT / "uetestproject" / "Plugins" / "BiomeMCP" / "Source"

    def files(root: Path) -> dict[str, bytes]:
        return {
            str(path.relative_to(root)): path.read_bytes()
            for path in root.rglob("*")
            if path.is_file() and path.name != ".DS_Store"  # written by the macOS Finder, ignored by git
        }

    assert files(PLUGIN) == files(bundled)
