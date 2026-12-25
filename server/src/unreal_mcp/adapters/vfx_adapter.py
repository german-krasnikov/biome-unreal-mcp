"""UnrealVFXAdapter — IVFXSystem backed by UnrealBridge."""
from __future__ import annotations

from typing import Any

from biome_editor.interfaces.vfx import IVFXSystem


class UnrealVFXAdapter(IVFXSystem):
    """Adapts IVFXSystem contract to UE bridge commands (Niagara)."""

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    @staticmethod
    def _target(object_path: str, component: str) -> dict:
        return {"label": object_path, **({"component": component} if component else {})}

    async def get_particle_system(self, object_path: str, *, component: str = "") -> dict:
        return await self._bridge.send("get_niagara", self._target(object_path, component))

    async def set_particle_property(self, object_path: str, prop: str, value: Any, *, component: str = "") -> dict:
        encoded = ",".join(map(str, value)) if isinstance(value, (tuple, list)) else str(value)
        return await self._bridge.send("set_niagara_param", {
            **self._target(object_path, component), "param": prop, "value": encoded,
        })

    async def play_particles(self, object_path: str, *, component: str = "") -> dict:
        return await self._bridge.send("play_niagara", self._target(object_path, component))

    async def stop_particles(self, object_path: str, *, component: str = "") -> dict:
        return await self._bridge.send("stop_niagara", self._target(object_path, component))
