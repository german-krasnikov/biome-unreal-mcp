"""System/engine tools — thin bridge wrappers."""
from __future__ import annotations


async def ping(bridge) -> dict:
    """Ping the UE plugin to verify connectivity."""
    return await bridge.send("ping", {})


async def get_version(bridge) -> dict:
    """Get UE engine version string."""
    return await bridge.send("get_version", {})


async def sync_ue(bridge) -> dict:
    """Trigger a hot-reload / Live Coding sync."""
    return await bridge.send("sync_ue", {})


async def get_compile_status(bridge) -> dict:
    """Get current compilation state and any errors."""
    return await bridge.send("get_compile_status", {})


async def get_capabilities(bridge) -> dict:
    """Get plugin capabilities, enabled tool categories, and feature flags."""
    return await bridge.send("get_capabilities", {})


async def doctor(bridge) -> dict:
    """Run diagnostics: check editor state, project config, plugin health."""
    return await bridge.send("doctor", {})
