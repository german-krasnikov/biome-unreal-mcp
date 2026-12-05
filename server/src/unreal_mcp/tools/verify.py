"""Verification tools — thin bridge wrappers."""
from __future__ import annotations

from biome_editor.interfaces.verify import reference_report, verification_report
from biome_mcp.errors import BiomeError, ErrorCode


async def _reference_check(bridge, command: str) -> dict:
    response = await bridge.send(command, {})
    if not response.get("ok"):
        raise BiomeError(ErrorCode.UNKNOWN, response.get("err") or f"{command} failed")
    decode = verification_report if command == "verify_after_change" else reference_report
    return decode(response.get("data"))


async def validate_references(bridge) -> dict:
    """Validate direct editable actor soft asset references in the current level."""
    return await _reference_check(bridge, "validate_references")


async def scan_scene(bridge) -> dict:
    """Scan the current scene for common issues."""
    return await bridge.send("scan_scene", {})


async def verify_after_change(bridge) -> dict:
    """Post-mutation verification: compile status + reference check."""
    return await _reference_check(bridge, "verify_after_change")


async def compile_preflight(bridge) -> dict:
    """Pre-mutation check: ensure no compile errors before proceeding."""
    return await bridge.send("compile_preflight", {})
