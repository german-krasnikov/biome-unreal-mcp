"""Tool module — register_all wires Phase 2 tools into an MCPServer instance."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer


def register_all(mcp: "MCPServer", bridge) -> None:
    """Register all Phase 2 MCP tools with the given server instance."""
    # Import with aliases to avoid shadowing by the inner @mcp.tool() closures
    from .scene import (
        get_scene_tree as _get_scene_tree,
        get_world_info as _get_world_info,
        load_level as _load_level,
        save_level as _save_level,
    )
    from .actors import (
        create_actor as _create_actor,
        delete_actor as _delete_actor,
        get_actor as _get_actor,
        rename_actor as _rename_actor,
        set_actor_property as _set_actor_property,
    )
    from .transform import (
        get_transform as _get_transform,
        set_position as _set_position,
        set_rotation as _set_rotation,
        set_scale as _set_scale,
        set_transform as _set_transform,
    )
    from .components import (
        add_component as _add_component,
        get_component as _get_component,
        list_components as _list_components,
        remove_component as _remove_component,
    )
    from .console import (
        execute_console_cmd as _execute_console_cmd,
        get_log as _get_log,
    )
    from .system import (
        get_compile_status as _get_compile_status,
        get_version as _get_version,
        ping as _ping,
        sync_ue as _sync_ue,
    )

    # --- Scene ---

    @mcp.tool()
    async def get_scene_tree(depth: int = 10) -> dict:
        """Get UE level actor hierarchy."""
        return await _get_scene_tree(bridge, depth=depth)

    @mcp.tool()
    async def load_level(path: str) -> dict:
        """Load a level by asset path."""
        return await _load_level(bridge, path=path)

    @mcp.tool()
    async def save_level() -> dict:
        """Save the current level."""
        return await _save_level(bridge)

    @mcp.tool()
    async def get_world_info() -> dict:
        """Get world name, actor count, loaded levels."""
        return await _get_world_info(bridge)

    # --- Actors ---

    @mcp.tool()
    async def create_actor(class_name: str, label: str) -> dict:
        """Spawn a new actor."""
        return await _create_actor(bridge, class_name=class_name, label=label)

    @mcp.tool()
    async def delete_actor(label: str) -> dict:
        """Delete an actor by label."""
        return await _delete_actor(bridge, label=label)

    @mcp.tool()
    async def get_actor(label: str) -> dict:
        """Get actor info by label."""
        return await _get_actor(bridge, label=label)

    @mcp.tool()
    async def set_actor_property(label: str, prop: str, value: str) -> dict:
        """Set a reflected property on an actor."""
        return await _set_actor_property(bridge, label=label, prop=prop, value=value)

    @mcp.tool()
    async def rename_actor(label: str, new_label: str) -> dict:
        """Rename an actor."""
        return await _rename_actor(bridge, label=label, new_label=new_label)

    # --- Transform ---

    @mcp.tool()
    async def get_transform(label: str) -> dict:
        """Get actor transform."""
        return await _get_transform(bridge, label=label)

    @mcp.tool()
    async def set_transform(
        label: str,
        location: list[float],
        rotation: list[float],
        scale: list[float],
    ) -> dict:
        """Set full transform on an actor."""
        return await _set_transform(bridge, label=label, location=location, rotation=rotation, scale=scale)

    @mcp.tool()
    async def set_position(label: str, x: float, y: float, z: float) -> dict:
        """Set actor world location."""
        return await _set_position(bridge, label=label, x=x, y=y, z=z)

    @mcp.tool()
    async def set_rotation(label: str, pitch: float, yaw: float, roll: float) -> dict:
        """Set actor world rotation."""
        return await _set_rotation(bridge, label=label, pitch=pitch, yaw=yaw, roll=roll)

    @mcp.tool()
    async def set_scale(label: str, x: float, y: float, z: float) -> dict:
        """Set actor scale."""
        return await _set_scale(bridge, label=label, x=x, y=y, z=z)

    # --- Components ---

    @mcp.tool()
    async def add_component(label: str, component_type: str) -> dict:
        """Add a component to an actor."""
        return await _add_component(bridge, label=label, component_type=component_type)

    @mcp.tool()
    async def remove_component(label: str, component_name: str) -> dict:
        """Remove a named component."""
        return await _remove_component(bridge, label=label, component_name=component_name)

    @mcp.tool()
    async def get_component(label: str, component_name: str) -> dict:
        """Get a component's properties."""
        return await _get_component(bridge, label=label, component_name=component_name)

    @mcp.tool()
    async def list_components(label: str) -> dict:
        """List all components on an actor."""
        return await _list_components(bridge, label=label)

    # --- Console ---

    @mcp.tool()
    async def get_log(count: int = 50) -> dict:
        """Get recent UE output log entries."""
        return await _get_log(bridge, count=count)

    @mcp.tool()
    async def execute_console_cmd(cmd: str) -> dict:
        """Execute a UE console command."""
        return await _execute_console_cmd(bridge, cmd=cmd)

    # --- System ---

    @mcp.tool()
    async def ping() -> dict:
        """Ping the UE plugin."""
        return await _ping(bridge)

    @mcp.tool()
    async def get_version() -> dict:
        """Get UE engine version."""
        return await _get_version(bridge)

    @mcp.tool()
    async def sync_ue() -> dict:
        """Trigger hot-reload / Live Coding sync."""
        return await _sync_ue(bridge)

    @mcp.tool()
    async def get_compile_status() -> dict:
        """Get compilation state and errors."""
        return await _get_compile_status(bridge)
