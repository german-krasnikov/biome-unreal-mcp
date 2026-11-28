"""Timeline/Sequencer tools — thin bridge wrappers."""
from __future__ import annotations


async def get_sequence(bridge, path: str) -> dict:
    """Get tracks and metadata for a ULevelSequence asset."""
    return await bridge.send("get_sequence", {"path": path})


async def add_track(bridge, path: str, track_type: str, target: str = "") -> dict:
    """Add a track to a ULevelSequence. Returns track index."""
    return await bridge.send("add_track", {"path": path, "track_type": track_type, "target": target})


async def set_key(bridge, path: str, track: int, time: float, value: str) -> dict:
    """Set a keyframe on a track section in a ULevelSequence."""
    return await bridge.send("set_key", {"path": path, "track": track, "time": time, "value": value})


async def get_keys(bridge, path: str, track: int) -> dict:
    """Get all keyframes on a track in a ULevelSequence."""
    return await bridge.send("get_keys", {"path": path, "track": track})


async def play_sequence(bridge, path: str, from_time: float = 0.0) -> dict:
    """Open sequencer and begin playback of a ULevelSequence."""
    return await bridge.send("play_sequence", {"path": path, "from_time": from_time})


async def stop_sequence(bridge, path: str) -> dict:
    """Stop sequencer playback."""
    return await bridge.send("stop_sequence", {"path": path})


async def remove_track(bridge, path: str, track: int) -> dict:
    """Remove a track from a ULevelSequence by index."""
    return await bridge.send("remove_track", {"path": path, "track": track})
