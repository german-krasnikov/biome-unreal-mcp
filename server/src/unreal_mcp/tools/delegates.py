"""Delegate/event dispatcher tools — thin bridge wrappers."""
from __future__ import annotations


async def list_delegates(bridge, label: str) -> dict:
    """List dynamic multicast delegates and event dispatchers on an actor."""
    return await bridge.send("list_delegates", {"label": label})


async def bind_delegate(
    bridge, label: str, delegate_name: str,
    target_label: str, function_name: str,
) -> dict:
    """Bind a function to a dynamic delegate on the named actor."""
    return await bridge.send("bind_delegate", {
        "label": label,
        "delegate_name": delegate_name,
        "target_label": target_label,
        "function_name": function_name,
    })


async def unbind_delegate(
    bridge, label: str, delegate_name: str, target_label: str = "",
) -> dict:
    """Remove a binding from a dynamic delegate."""
    return await bridge.send("unbind_delegate", {
        "label": label,
        "delegate_name": delegate_name,
        "target_label": target_label,
    })


async def get_delegate_bindings(bridge, label: str, delegate_name: str) -> dict:
    """Get all current bindings for a specific delegate."""
    return await bridge.send("get_delegate_bindings", {
        "label": label,
        "delegate_name": delegate_name,
    })
