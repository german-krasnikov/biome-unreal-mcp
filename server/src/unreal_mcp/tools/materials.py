"""Material tools — thin bridge wrappers."""
from __future__ import annotations


async def create_material(bridge, path: str, parent: str) -> dict:
    """Create a new UMaterialInstanceConstant from a parent material."""
    return await bridge.send("create_material", {"path": path, "parent": parent})


async def get_material(bridge, path: str) -> dict:
    """Get scalar, vector, and texture parameters of a material asset."""
    return await bridge.send("get_material", {"path": path})


async def set_material_param(bridge, path: str, param: str, value: str) -> dict:
    """Set a scalar, vector, or texture parameter on a material instance."""
    return await bridge.send("set_material_param", {"path": path, "param": param, "value": value})


async def assign_material(bridge, label: str, material: str, slot: int = 0) -> dict:
    """Assign a material to a mesh slot on the named actor."""
    return await bridge.send("assign_material", {"label": label, "material": material, "slot": slot})


async def list_material_params(bridge, path: str) -> dict:
    """List all exposed parameters (scalar, vector, texture) of a material."""
    return await bridge.send("list_material_params", {"path": path})
