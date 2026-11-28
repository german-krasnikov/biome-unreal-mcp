"""Animation tools — thin bridge wrappers."""
from __future__ import annotations


async def list_anims(bridge, label: str) -> dict:
    """List UAnimSequence assets compatible with the skeleton on the named actor."""
    return await bridge.send("list_anims", {"label": label})


async def play_anim(bridge, label: str, anim_path: str, loop: bool = False, speed: float = 1.0) -> dict:
    """Play an animation on the named actor's SkeletalMeshComponent."""
    return await bridge.send("play_anim", {
        "label": label, "anim_path": anim_path, "loop": loop, "speed": speed,
    })


async def stop_anim(bridge, label: str) -> dict:
    """Stop the current animation on the named actor."""
    return await bridge.send("stop_anim", {"label": label})


async def get_anim(bridge, anim_path: str) -> dict:
    """Get metadata for an animation asset: duration, track count, skeleton."""
    return await bridge.send("get_anim", {"anim_path": anim_path})


async def set_anim_property(bridge, label: str, prop: str, value: str) -> dict:
    """Set a property on an AnimInstance variable by name."""
    return await bridge.send("set_anim_property", {"label": label, "prop": prop, "value": value})
