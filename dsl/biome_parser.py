"""Simple line-oriented parser for the SURFACE tools .biome format.

Handles: SURFACE / TOOL / FORWARD / HANDLER / MODULE / FUNC / CMD / LEVEL / ARG / END / # comments.
Default values: bare tokens (3, True, None) or single-quoted strings ('res://').
ARG supports optional AS <internal_name> for kwarg remapping.
"""
import ast
from pathlib import Path

try:
    from biome_editor.tool_schema import ArgSchema, ToolEffect, ToolSchema
    _HAS_BIOME_EDITOR = True
except ImportError:
    _HAS_BIOME_EDITOR = False

_NO_DEFAULT = object()  # sentinel: arg has no default value

# Symbolic DEFAULT constants used in biome DSL (tool.construct ARG pattern
# [A-Za-z0-9_.'"/:=\-]+ disallows '*' and ','  — use these names instead).
_SYMBOL_MAP = {
    "GLOB_ALL": "*",
    "ORIGIN": "0,0,0",
    "OFFSET_UP": "0,0,100",
}


def parse_biome(filepath: Path | str) -> list[dict]:
    """Parse a .biome file; return list of tool dicts."""
    tools: list[dict] = []
    current: dict | None = None

    for raw in Path(filepath).read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith("SURFACE"):
            continue

        if line.startswith("TOOL "):
            current = _parse_tool_line(line)
            tools.append(current)

        elif line == "FORWARD" and current is not None:
            current["forward"] = True

        elif line.startswith("HANDLER ") and current is not None:
            current["handler"] = line.split(None, 1)[1].strip()

        elif line.startswith("MODULE ") and current is not None:
            current["module"] = line.split(None, 1)[1].strip()

        elif line.startswith("FUNC ") and current is not None:
            current["func"] = line.split(None, 1)[1].strip()

        elif line.startswith("CMD ") and current is not None:
            current["cmd"] = line.split(None, 1)[1].strip()

        elif line.startswith("LEVEL ") and current is not None:
            token = line.split(None, 1)[1].strip()
            current["level"] = "ALWAYS" if token == "ALWAYS" else int(token)

        elif line.startswith("TAG ") and current is not None:
            current["tags"].append(line.split(None, 1)[1].strip())

        elif line.startswith("BLAST ") and current is not None:
            current["blast"] = int(line.split(None, 1)[1].strip())

        elif line.startswith("CATEGORY ") and current is not None:
            current["category"] = line.split(None, 1)[1].strip()

        elif line.startswith("SUMMARY ") and current is not None:
            current["summary"] = line.split(None, 1)[1].strip()

        elif line.startswith("EXPECT ") and current is not None:
            raw = line.split(None, 1)[1].strip()
            current["expect"] = raw.strip('"')

        elif line.startswith("READ ") and current is not None:
            current["reads"].extend(line.split(None, 1)[1].strip().split())

        elif line.startswith("ACTION ") and current is not None:
            current["actions"] = line.split(None, 1)[1].strip().split()

        elif line.startswith("ARG ") and current is not None:
            arg = _parse_arg_line(line)
            if arg:
                current["args"].append(arg)

        elif line == "END":
            current = None

    return tools


def _parse_tool_line(line: str) -> dict:
    """Parse: TOOL name CATEGORY EFFECT "summary" """
    q_close = line.rfind('"')
    q_open = line.rfind('"', 0, q_close)
    summary = line[q_open + 1:q_close] if q_open >= 0 else ""
    tokens = line[:q_open].split() if q_open >= 0 else line.split()
    return {
        "name": tokens[1],
        "category": tokens[2] if len(tokens) > 2 else "",
        "effect": tokens[3] if len(tokens) > 3 else "",
        "summary": summary,
        "args": [],
        "level": None,
        "forward": False,
        "handler": None,
        "module": None,
        "func": None,
        "cmd": None,
        "tags": [],
        "blast": None,
        "expect": None,
        "reads": [],
        "actions": [],
    }


def _parse_arg_line(line: str) -> dict | None:
    """Parse: ARG name type [AS internal] [DEFAULT value|'value'] "description" """
    q_close = line.rfind('"')
    q_open = line.rfind('"', 0, q_close)
    if q_open < 0:
        return None
    desc = line[q_open + 1:q_close]
    rest = line[:q_open].strip()

    tokens = rest.split()
    if len(tokens) < 3:
        return None

    name = tokens[1]
    type_ = tokens[2]
    internal_name = None
    default = _NO_DEFAULT

    idx = 3
    if idx < len(tokens) and tokens[idx] == "AS":
        idx += 1
        if idx < len(tokens):
            internal_name = tokens[idx]
            idx += 1

    if idx < len(tokens) and tokens[idx] == "DEFAULT":
        default = _parse_default(" ".join(tokens[idx + 1:]))

    return {
        "name": name,
        "type": type_,
        "internal_name": internal_name,
        "default": default,
        "description": desc,
        "required": default is _NO_DEFAULT,
    }


def _parse_default(raw: str):
    """Parse a DEFAULT value token or single-quoted string."""
    raw = raw.strip()
    if raw in _SYMBOL_MAP:
        return _SYMBOL_MAP[raw]
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1]
    if raw == "None":
        return None
    if raw == "True":
        return True
    if raw == "False":
        return False
    try:
        return ast.literal_eval(raw)
    except (ValueError, SyntaxError):
        return raw


def parse_settings(filepath: Path | str) -> dict:
    """Parse a SURFACE settings .biome file.

    Returns dict with keys: settings, presets, states.
    """
    settings: list[dict] = []
    presets: list[dict] = []
    states: list[dict] = []
    current_preset: dict | None = None

    for raw in Path(filepath).read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("SURFACE") or line == "END":
            if current_preset is not None and line == "END":
                presets.append(current_preset)
                current_preset = None
            continue

        if line.startswith("SETTING "):
            settings.append(_parse_setting_line(line))

        elif line.startswith("PRESET "):
            q_close = line.rfind('"')
            q_open = line.rfind('"', 0, q_close)
            desc = line[q_open + 1:q_close] if q_open >= 0 else ""
            name = line.split(None, 2)[1]
            current_preset = {"name": name, "description": desc, "enable": [], "disable": []}

        elif line.startswith("ENABLE ") and current_preset is not None:
            current_preset["enable"] = line.split()[1:]

        elif line.startswith("DISABLE ") and current_preset is not None:
            current_preset["disable"] = line.split()[1:]

        elif line.startswith("STATE "):
            states.append(_parse_state_line(line))

    return {"settings": settings, "presets": presets, "states": states}


def _parse_setting_line(line: str) -> dict:
    """Parse: SETTING name type [DEFAULT val] [MIN n] [MAX n] [enum=...] "desc" """
    q_close = line.rfind('"')
    q_open = line.rfind('"', 0, q_close)
    desc = line[q_open + 1:q_close] if q_open >= 0 else ""
    tokens = (line[:q_open] if q_open >= 0 else line).split()

    name = tokens[1]
    type_raw = tokens[2]
    enum_values = []
    if type_raw.startswith("enum="):
        enum_values = type_raw.split("=", 1)[1].split(",")
        type_raw = "enum"

    result = {
        "name": name, "type": type_raw, "description": desc,
        "default": None, "min": None, "max": None, "enum_values": enum_values,
    }
    idx = 3
    while idx < len(tokens):
        if tokens[idx] == "DEFAULT":
            idx += 1
            result["default"] = _parse_default(tokens[idx]) if idx < len(tokens) else None
        elif tokens[idx] == "MIN":
            idx += 1
            result["min"] = int(tokens[idx]) if idx < len(tokens) else None
        elif tokens[idx] == "MAX":
            idx += 1
            result["max"] = int(tokens[idx]) if idx < len(tokens) else None
        idx += 1
    return result


def _parse_state_line(line: str) -> dict:
    """Parse: STATE name COLOR color LABEL "label" "desc" """
    parts = line.split('"')
    tokens = parts[0].split()
    name = tokens[1]
    color = ""
    label = ""
    desc = ""
    idx = 2
    while idx < len(tokens):
        if tokens[idx] == "COLOR":
            idx += 1
            color = tokens[idx] if idx < len(tokens) else ""
        elif tokens[idx] == "LABEL":
            break
        idx += 1
    if len(parts) >= 4:
        label = parts[1]
        desc = parts[3]
    elif len(parts) >= 2:
        label = parts[1]
    return {"name": name, "color": color, "label": label, "description": desc}


def parse_protocol(filepath: Path | str) -> list[dict]:
    """Parse a SURFACE protocol .biome file; return list of CONST dicts.

    Each dict: {"name": str, "value": int|float|str, "type": "int"|"float"|"str"}
    """
    consts: list[dict] = []
    for raw in Path(filepath).read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("SURFACE") or line == "END":
            continue
        if line.startswith("CONST "):
            parts = line.split(None, 2)
            if len(parts) < 3:
                continue
            name, raw_val = parts[1], parts[2]
            value, type_ = _parse_const_value(raw_val)
            consts.append({"name": name, "value": value, "type": type_})
    return consts


def _parse_const_value(raw: str) -> tuple:
    """Parse a CONST value; return (value, type_str)."""
    raw = raw.strip()
    if raw.startswith('"') and raw.endswith('"'):
        return raw[1:-1], "str"
    if "." in raw:
        try:
            return float(raw), "float"
        except ValueError:
            pass
    try:
        return int(raw), "int"
    except ValueError:
        return raw, "str"
