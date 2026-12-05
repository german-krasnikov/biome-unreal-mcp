"""Validate Unreal's public commands before translating them to private editor routes."""

import json
from typing import Any

from biome_editor.engine_response import mcp_tool_result
from biome_editor.interfaces.verify import verification_report
from biome_editor.public_names import validate_public_catalog
from fastmcp.exceptions import ToolError

from .tools._generated_catalog import DECLARED_TOOL_NAMES, TOOL_CATALOG

validate_public_catalog("unreal", DECLARED_TOOL_NAMES)


def _command(name: str, args: dict[str, Any]) -> str:
    spec = TOOL_CATALOG.get(name)
    if spec is None:
        raise ValueError(f"Unknown Unreal tool {name!r}")
    parameters = {parameter["name"]: parameter for parameter in spec["args"]}
    unknown = args.keys() - parameters.keys()
    if unknown:
        raise ValueError(f"Unknown arguments for {name}: {', '.join(sorted(unknown))}")
    missing = [key for key, parameter in parameters.items() if parameter["required"] and key not in args]
    if missing:
        raise ValueError(f"Missing required arguments for {name}: {', '.join(missing)}")
    return spec["wire_command"]


def _batch_commands(source: str) -> str:
    try:
        commands = json.loads(source)
    except (ValueError, TypeError) as error:
        raise ValueError("execute_batch requires commands as a JSON array") from error
    if not isinstance(commands, list):
        raise ValueError("execute_batch requires commands as a JSON array")

    translated = []
    for index, entry in enumerate(commands):
        if not isinstance(entry, dict) or not isinstance(entry.get("cmd"), str):
            raise ValueError(f"Batch command {index} must have a string cmd")
        name, args = entry["cmd"], entry.get("args", {})
        if not isinstance(args, dict):
            raise ValueError(f"Batch command {index} args must be an object")
        if name == "execute_batch":
            raise ValueError("execute_batch cannot be nested")
        try:
            wire = _command(name, args)
        except ValueError as error:
            raise ValueError(f"Batch command {index}: {error}") from error
        translated.append({"cmd": wire, "args": args})
    return json.dumps(translated, ensure_ascii=False)


def prepare_public_call(name: str, args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    wire = _command(name, args)
    if name == "execute_batch":
        args = {"commands": _batch_commands(args["commands"])}
    return wire, args


def validate_public_response(name: str, response: dict) -> None:
    if response.get("ok") is False:
        raise ValueError(str(response.get("err") or "unknown"))
    if name == "verify_after_change":
        try:
            verification_report(response.get("data"))
        except ValueError as error:
            raise ValueError(f"Invalid editor verification report: {error}") from error


async def call_public_tool(bridge, name: str, args: dict[str, Any], *, structured: bool = False):
    try:
        wire, prepared = prepare_public_call(name, args)
    except ValueError as error:
        raise ToolError(str(error)) from error
    response = await bridge.send(wire, prepared)
    try:
        validate_public_response(name, response)
    except ValueError as error:
        raise ToolError(str(error)) from error
    return mcp_tool_result(response, structured=structured)
