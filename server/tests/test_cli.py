"""TDD tests for T9: BiomeCLI wiring in cli.py."""
from __future__ import annotations

import pytest


def test_cli_list_exits_zero(capsys):
    """T9: `cli list` exits 0 and shows tool names."""
    from unreal_mcp.cli import main
    with pytest.raises(SystemExit) as exc:
        main(["list"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "get_scene_tree" in out


def test_cli_version_exits_zero(capsys):
    """T9: `cli version` exits 0 and prints version string."""
    from unreal_mcp.cli import main
    with pytest.raises(SystemExit) as exc:
        main(["version"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "biome-unreal-mcp" in out


def test_cli_port_exits_zero(capsys):
    """T9: `cli port` exits 0 and prints a port number."""
    from unreal_mcp.cli import main
    with pytest.raises(SystemExit) as exc:
        main(["port"])
    assert exc.value.code == 0
    out = capsys.readouterr().out.strip()
    assert out.isdigit(), f"Expected port number, got: {out!r}"


def test_cli_describe_exits_zero(capsys):
    """T9 BiomeCLI: `describe get_scene_tree` is a BiomeCLI builtin not in argparse."""
    from unreal_mcp.cli import main
    with pytest.raises(SystemExit) as exc:
        main(["describe", "get_scene_tree"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "get_scene_tree" in out
