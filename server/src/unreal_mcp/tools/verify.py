"""Verification tools — thin bridge wrappers."""
from __future__ import annotations


async def validate_references(bridge) -> dict:
    """Validate all asset references in the current level."""
    return await bridge.send("validate_references", {})


async def scan_scene(bridge) -> dict:
    """Scan the current scene for common issues."""
    return await bridge.send("scan_scene", {})


async def verify_after_change(bridge) -> dict:
    """Post-mutation verification: compile status + reference check."""
    return await bridge.send("verify_after_change", {})


async def compile_preflight(bridge) -> dict:
    """Pre-mutation check: ensure no compile errors before proceeding."""
    return await bridge.send("compile_preflight", {})
