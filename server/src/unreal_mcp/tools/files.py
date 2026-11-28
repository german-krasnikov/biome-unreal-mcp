"""Filesystem tools — thin bridge wrappers."""
from __future__ import annotations


async def read_file(bridge, path: str, max_lines: int = 500) -> dict:
    """Read a text file from the project directory."""
    return await bridge.send("read_file", {"path": path, "max_lines": max_lines})


async def write_file(
    bridge, path: str, content: str, create_dirs: bool = True,
) -> dict:
    """Write content to a file in the project directory."""
    return await bridge.send("write_file", {
        "path": path,
        "content": content,
        "create_dirs": create_dirs,
    })


async def list_dir(
    bridge, path: str = ".", pattern: str = "*", recursive: bool = False,
) -> dict:
    """List files and directories at a path relative to the project root."""
    return await bridge.send("list_dir", {
        "path": path,
        "pattern": pattern,
        "recursive": recursive,
    })


async def search_files(
    bridge, pattern: str, path: str = ".",
    content_search: bool = False, max_results: int = 50,
) -> dict:
    """Search for files by name pattern or content regex."""
    return await bridge.send("search_files", {
        "pattern": pattern,
        "path": path,
        "content_search": content_search,
        "max_results": max_results,
    })
