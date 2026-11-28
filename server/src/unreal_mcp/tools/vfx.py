"""VFX (Niagara) tools — thin bridge wrappers."""
from __future__ import annotations


async def get_niagara(bridge, label: str) -> dict:
    """Get UNiagaraSystem info and exposed parameters on the named actor."""
    return await bridge.send("get_niagara", {"label": label})


async def set_niagara_param(bridge, label: str, param: str, value: str) -> dict:
    """Set an exposed parameter on a UNiagaraComponent by name and type."""
    return await bridge.send("set_niagara_param", {"label": label, "param": param, "value": value})


async def play_niagara(bridge, label: str) -> dict:
    """Activate the Niagara system on the named actor (resets first)."""
    return await bridge.send("play_niagara", {"label": label})


async def stop_niagara(bridge, label: str) -> dict:
    """Deactivate the Niagara system on the named actor."""
    return await bridge.send("stop_niagara", {"label": label})
