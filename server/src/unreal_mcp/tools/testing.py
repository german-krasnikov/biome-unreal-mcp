"""Automation test tools — thin bridge wrappers."""
from __future__ import annotations


async def run_tests(bridge, filter: str = "", mode: str = "editor") -> dict:
    """Run Unreal Automation tests by filter pattern."""
    return await bridge.send("run_tests", {"filter": filter, "mode": mode})


async def get_test_run(bridge, run_id: str) -> dict:
    """Get results of a test run by run_id."""
    return await bridge.send("get_test_run", {"run_id": run_id})


async def run_tests_wait(
    bridge, filter: str = "", mode: str = "editor", timeout: float = 300.0,
) -> dict:
    """Run Automation tests and block until complete."""
    return await bridge.send("run_tests_wait", {
        "filter": filter,
        "mode": mode,
        "timeout": timeout,
    })
