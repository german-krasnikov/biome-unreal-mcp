"""Blueprint tools — thin bridge wrappers."""
from __future__ import annotations


async def get_bp(bridge, path: str) -> dict:
    """Get metadata for a Blueprint asset: parent class, variables, functions."""
    return await bridge.send("get_bp", {"path": path})


async def list_bp_variables(bridge, path: str) -> dict:
    """List all editable variables in a Blueprint's class defaults."""
    return await bridge.send("list_bp_variables", {"path": path})


async def set_bp_variable(bridge, path: str, variable: str, value: str) -> dict:
    """Set a default variable value on a Blueprint's Class Default Object."""
    return await bridge.send("set_bp_variable", {"path": path, "variable": variable, "value": value})


async def compile_bp(bridge, path: str) -> dict:
    """Compile a Blueprint and return errors/warnings from FCompilerResultsLog."""
    return await bridge.send("compile_bp", {"path": path})
