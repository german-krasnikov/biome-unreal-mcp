"""UnrealTestingAdapter — ITestingSystem backed by UnrealBridge."""
from __future__ import annotations

from biome_editor.interfaces import ITestingSystem


class UnrealTestingAdapter(ITestingSystem):

    def __init__(self, bridge) -> None:
        self._bridge = bridge

    async def run_tests(self, filter: str = "", mode: str = "editor") -> dict:
        return await self._bridge.send("run_tests", {"filter": filter, "mode": mode})

    async def get_test_run(self, run_id: str) -> dict:
        return await self._bridge.send("get_test_run", {"run_id": run_id})
