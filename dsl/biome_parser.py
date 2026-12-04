"""Project protocol and settings readers, and the shared tool catalog adapter."""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "biome-game-engine-core-mcp/dsl"))
from product_codegen import read_tool_catalog  # noqa: E402

_NO_DEFAULT = object()


def parse_biome(filepath: Path | str) -> list[dict]:
    return read_tool_catalog(filepath, _NO_DEFAULT)


def _parse_default(raw: str):
    """Parse a DEFAULT value token or single-quoted string."""
    raw = raw.strip()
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
