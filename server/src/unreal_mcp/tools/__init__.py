"""Tool module — register_all wires all 57 tools into an MCPServer instance."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer


def register_all(mcp: "MCPServer", bridge) -> None:
    """Register all Phase 2+3 MCP tools with the given server instance."""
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
    from .materials import (
        create_material as _create_material,
        get_material as _get_material,
        set_material_param as _set_material_param,
        assign_material as _assign_material,
        list_material_params as _list_material_params,
    )
    from .animation import (
        list_anims as _list_anims,
        play_anim as _play_anim,
        stop_anim as _stop_anim,
        get_anim as _get_anim,
        set_anim_property as _set_anim_property,
    )
    from .vfx import (
        get_niagara as _get_niagara,
        set_niagara_param as _set_niagara_param,
        play_niagara as _play_niagara,
        stop_niagara as _stop_niagara,
    )
    from .timeline import (
        get_sequence as _get_sequence,
        add_track as _add_track,
        set_key as _set_key,
        get_keys as _get_keys,
        play_sequence as _play_sequence,
        stop_sequence as _stop_sequence,
    )
    from .blueprint import (
        get_bp as _get_bp,
        list_bp_variables as _list_bp_variables,
        set_bp_variable as _set_bp_variable,
        compile_bp as _compile_bp,
    )
    from .viewport import (
        screenshot as _screenshot,
        get_camera as _get_camera,
        set_camera as _set_camera,
    )
    from .play import (
        start_pie as _start_pie,
        stop_pie as _stop_pie,
        is_playing as _is_playing,
    )
    from .assets import (
        list_assets as _list_assets,
        import_asset as _import_asset,
        get_asset_info as _get_asset_info,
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

    # --- Materials ---

    @mcp.tool()
    async def create_material(path: str, parent: str) -> dict:
        """Create a new UMaterialInstanceConstant from a parent material."""
        return await _create_material(bridge, path=path, parent=parent)

    @mcp.tool()
    async def get_material(path: str) -> dict:
        """Get scalar, vector, and texture parameters of a material asset."""
        return await _get_material(bridge, path=path)

    @mcp.tool()
    async def set_material_param(path: str, param: str, value: str) -> dict:
        """Set a scalar, vector, or texture parameter on a material instance."""
        return await _set_material_param(bridge, path=path, param=param, value=value)

    @mcp.tool()
    async def assign_material(label: str, material: str, slot: int = 0) -> dict:
        """Assign a material to a mesh slot on the named actor."""
        return await _assign_material(bridge, label=label, material=material, slot=slot)

    @mcp.tool()
    async def list_material_params(path: str) -> dict:
        """List all exposed parameters of a material."""
        return await _list_material_params(bridge, path=path)

    # --- Animation ---

    @mcp.tool()
    async def list_anims(label: str) -> dict:
        """List UAnimSequence assets for the named actor's skeleton."""
        return await _list_anims(bridge, label=label)

    @mcp.tool()
    async def play_anim(label: str, anim_path: str, loop: bool = False, speed: float = 1.0) -> dict:
        """Play an animation on the named actor."""
        return await _play_anim(bridge, label=label, anim_path=anim_path, loop=loop, speed=speed)

    @mcp.tool()
    async def stop_anim(label: str) -> dict:
        """Stop the current animation on the named actor."""
        return await _stop_anim(bridge, label=label)

    @mcp.tool()
    async def get_anim(anim_path: str) -> dict:
        """Get metadata for an animation asset."""
        return await _get_anim(bridge, anim_path=anim_path)

    @mcp.tool()
    async def set_anim_property(label: str, prop: str, value: str) -> dict:
        """Set an AnimInstance variable on the named actor."""
        return await _set_anim_property(bridge, label=label, prop=prop, value=value)

    # --- VFX ---

    @mcp.tool()
    async def get_niagara(label: str) -> dict:
        """Get UNiagaraSystem info and exposed parameters."""
        return await _get_niagara(bridge, label=label)

    @mcp.tool()
    async def set_niagara_param(label: str, param: str, value: str) -> dict:
        """Set an exposed parameter on a UNiagaraComponent."""
        return await _set_niagara_param(bridge, label=label, param=param, value=value)

    @mcp.tool()
    async def play_niagara(label: str) -> dict:
        """Activate the Niagara system on the named actor."""
        return await _play_niagara(bridge, label=label)

    @mcp.tool()
    async def stop_niagara(label: str) -> dict:
        """Deactivate the Niagara system on the named actor."""
        return await _stop_niagara(bridge, label=label)

    # --- Timeline ---

    @mcp.tool()
    async def get_sequence(path: str) -> dict:
        """Get tracks and metadata for a ULevelSequence asset."""
        return await _get_sequence(bridge, path=path)

    @mcp.tool()
    async def add_track(path: str, track_type: str, target: str = "") -> dict:
        """Add a track to a ULevelSequence."""
        return await _add_track(bridge, path=path, track_type=track_type, target=target)

    @mcp.tool()
    async def set_key(path: str, track: int, time: float, value: str) -> dict:
        """Set a keyframe on a track section in a ULevelSequence."""
        return await _set_key(bridge, path=path, track=track, time=time, value=value)

    @mcp.tool()
    async def get_keys(path: str, track: int) -> dict:
        """Get all keyframes on a track in a ULevelSequence."""
        return await _get_keys(bridge, path=path, track=track)

    @mcp.tool()
    async def play_sequence(path: str, from_time: float = 0.0) -> dict:
        """Begin playback of a ULevelSequence."""
        return await _play_sequence(bridge, path=path, from_time=from_time)

    @mcp.tool()
    async def stop_sequence(path: str) -> dict:
        """Stop sequencer playback."""
        return await _stop_sequence(bridge, path=path)

    # --- Blueprint ---

    @mcp.tool()
    async def get_bp(path: str) -> dict:
        """Get metadata for a Blueprint asset."""
        return await _get_bp(bridge, path=path)

    @mcp.tool()
    async def list_bp_variables(path: str) -> dict:
        """List all editable variables in a Blueprint."""
        return await _list_bp_variables(bridge, path=path)

    @mcp.tool()
    async def set_bp_variable(path: str, variable: str, value: str) -> dict:
        """Set a default variable value on a Blueprint's CDO."""
        return await _set_bp_variable(bridge, path=path, variable=variable, value=value)

    @mcp.tool()
    async def compile_bp(path: str) -> dict:
        """Compile a Blueprint and return errors/warnings."""
        return await _compile_bp(bridge, path=path)

    # --- Viewport ---

    @mcp.tool()
    async def screenshot() -> dict:
        """Capture the active editor viewport as base64 PNG."""
        return await _screenshot(bridge)

    @mcp.tool()
    async def get_camera() -> dict:
        """Get the editor viewport camera location, rotation, and FOV."""
        return await _get_camera(bridge)

    @mcp.tool()
    async def set_camera(location: str = "", rotation: str = "") -> dict:
        """Set the editor viewport camera location and rotation."""
        return await _set_camera(bridge, location=location, rotation=rotation)

    # --- Play ---

    @mcp.tool()
    async def start_pie(simulate: bool = False) -> dict:
        """Request Play In Editor (PIE) session."""
        return await _start_pie(bridge, simulate=simulate)

    @mcp.tool()
    async def stop_pie() -> dict:
        """Request end of the current PIE session."""
        return await _stop_pie(bridge)

    @mcp.tool()
    async def is_playing() -> dict:
        """Get current PIE state: 'stopped', 'playing', or 'simulating'."""
        return await _is_playing(bridge)

    # --- Assets ---

    @mcp.tool()
    async def list_assets(path: str = "/Game/", class_filter: str = "", recursive: bool = True) -> dict:
        """List assets under a /Game/... path, optionally filtered by class."""
        return await _list_assets(bridge, path=path, class_filter=class_filter, recursive=recursive)

    @mcp.tool()
    async def import_asset(source_path: str, dest_path: str) -> dict:
        """Trigger asset import for a file on disk into the /Game/... path."""
        return await _import_asset(bridge, source_path=source_path, dest_path=dest_path)

    @mcp.tool()
    async def get_asset_info(path: str) -> dict:
        """Get metadata for an asset: class, package name, tags, file size."""
        return await _get_asset_info(bridge, path=path)
