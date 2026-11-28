"""Asset registry tools — list, import, get info."""
from __future__ import annotations


async def list_assets(
    bridge,
    path: str = "/Game/",
    class_filter: str = "",
    recursive: bool = True,
) -> dict:
    """List assets under a /Game/... path, optionally filtered by class."""
    return await bridge.send("list_assets", {
        "path": path,
        "class_filter": class_filter,
        "recursive": recursive,
    })


async def import_asset(bridge, source_path: str, dest_path: str) -> dict:
    """Trigger asset import for a file on disk into the /Game/... path."""
    return await bridge.send("import_asset", {"source_path": source_path, "dest_path": dest_path})


async def get_asset_info(bridge, path: str) -> dict:
    """Get metadata for an asset: class, package name, tags, file size."""
    return await bridge.send("get_asset_info", {"path": path})


async def create_asset(
    bridge, path: str, asset_class: str, factory: str = "",
) -> dict:
    """Create a new asset of the given class at the specified path."""
    return await bridge.send("create_asset", {
        "path": path,
        "asset_class": asset_class,
        "factory": factory,
    })


async def delete_asset(bridge, path: str, force: bool = False) -> dict:
    """Delete an asset from the content browser."""
    return await bridge.send("delete_asset", {"path": path, "force": force})


async def rescan_assets(bridge) -> dict:
    """Force rescan of asset registry."""
    return await bridge.send("rescan_assets", {})
