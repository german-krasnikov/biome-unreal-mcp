"""Public names must be consistent across Unreal's MCP, CLI, and batch surfaces."""

import json
from unittest.mock import AsyncMock

from biome_editor.public_names import public_vocabulary, validate_public_catalog
from fastmcp import Client

from unreal_mcp.cli import _build_cli
from unreal_mcp.server import create_server
from unreal_mcp.tools._generated_catalog import DECLARED_TOOL_NAMES, TOOL_CATALOG

VOCABULARY = public_vocabulary("unreal")
RETIRED = {old: name for name, old in VOCABULARY.items() if old}
PRIVATE = {*RETIRED, "project_path"}


def test_complete_declarations_and_engine_specific_actor_scope():
    validate_public_catalog("unreal", DECLARED_TOOL_NAMES)
    assert len(DECLARED_TOOL_NAMES) == len(TOOL_CATALOG) == 107
    assert len(RETIRED) == 35
    assert {name: TOOL_CATALOG[name]["wire_command"] for name in RETIRED.values()} == {
        name: old for old, name in RETIRED.items()
    }
    assert TOOL_CATALOG["get_actor"]["wire_command"] == "get_actor"
    assert TOOL_CATALOG["describe_node"]["wire_command"] == "describe_actor"
    assert TOOL_CATALOG["get_node_properties"]["wire_command"] == "get_actor_properties"


async def test_full_and_compact_mcp_reject_private_names():
    bridge = AsyncMock()
    bridge.send.return_value = {"ok": True, "data": "editor result"}
    async with Client(create_server(bridge)) as client:
        assert {tool.name for tool in await client.list_tools()} == set(TOOL_CATALOG)
        for old in sorted(PRIVATE):
            result = await client.call_tool(old, {}, raise_on_error=False)
            assert result.is_error, old
            result = await client.call_tool(
                "execute_batch", {"commands": json.dumps([{"cmd": "ping"}, {"cmd": old}])},
                raise_on_error=False,
            )
            assert result.is_error and repr(old) in result.content[0].text, old
        bridge.send.assert_not_awaited()

    async with Client(create_server(bridge, compact=True)) as client:
        for old in sorted(PRIVATE):
            for entry in ("tool_help", "read_game_tool", "edit_game_tool"):
                result = await client.call_tool(entry, {"tool": old}, raise_on_error=False)
                assert result.is_error, (entry, old)
        result = await client.call_tool("edit_game_tool", {
            "tool": "execute_batch",
            "args": {"commands": json.dumps([{"cmd": "ping"}, {"cmd": "project_path"}])},
        }, raise_on_error=False)
        assert result.is_error and "project_path" in result.content[0].text
        help_result = await client.call_tool("tool_help", {"tool": "describe_node", "full": True})
        assert json.loads(help_result.content[0].text)["inputSchema"]["required"] == ["label"]
        bridge.send.assert_not_awaited()
        result = await client.call_tool("read_game_tool", {
            "tool": "describe_node", "args": {"label": "Fixture"},
        })
        assert result.content[0].text == "editor result"
        bridge.send.assert_awaited_once_with("describe_actor", {"label": "Fixture"})


def test_cli_has_only_public_names_and_rejects_mixed_batches(monkeypatch, capsys):
    bridge = AsyncMock()
    bridge.send.return_value = {"ok": True, "data": "editor result"}
    monkeypatch.setattr("unreal_mcp.bridge.UnrealBridge", lambda: bridge)
    cli = _build_cli()
    assert {tool["name"] for tool in cli.provider.list_tools()} == set(TOOL_CATALOG)
    for old in sorted(PRIVATE):
        assert cli.dispatch_one(["describe", old]) != 0, old
        assert cli.dispatch_one(["call", old]) != 0, old
        assert cli.dispatch_one([old]) != 0, old
        commands = json.dumps([{"cmd": "ping"}, {"cmd": old}])
        assert cli.dispatch_one(["execute_batch", f"commands={commands}"]) != 0, old
    bridge.connect.assert_not_awaited()
    bridge.send.assert_not_awaited()
    capsys.readouterr()

    assert cli.dispatch_one(["describe_node", "label=Fixture"]) == 0
    assert capsys.readouterr().out.strip() == "editor result"
    bridge.send.assert_awaited_once_with("describe_actor", {"label": "Fixture"})


async def test_batch_checks_all_entries_then_sends_one_native_transaction():
    bridge = AsyncMock()
    bridge.send.return_value = {"ok": True, "data": "editor result"}
    valid = {"cmd": "rename_node", "args": {"label": "Before", "new_label": "After"}}
    test_cases = [
        {"cmd": "execute_batch", "args": {"commands": "[]"}},
        {"cmd": "rename_node", "args": {"label": "Before"}},
        {"cmd": "rename_node", "args": {**valid["args"], "unexpected": True}},
        {"cmd": "describe_node", "args": ["After"]},
    ]
    async with Client(create_server(bridge)) as client:
        for bad in test_cases:
            result = await client.call_tool(
                "execute_batch", {"commands": json.dumps([valid, bad])}, raise_on_error=False,
            )
            assert result.is_error, bad
        bridge.send.assert_not_awaited()

        commands = json.dumps([valid, {"cmd": "describe_node", "args": {"label": "After"}}])
        result = await client.call_tool("execute_batch", {"commands": commands})
        assert result.content[0].text == "editor result"
        assert bridge.send.await_count == 1
        wire, args = bridge.send.await_args.args
        assert wire == "batch"
        assert json.loads(args["commands"]) == [
            {"cmd": "rename_actor", "args": valid["args"]},
            {"cmd": "describe_actor", "args": {"label": "After"}},
        ]
