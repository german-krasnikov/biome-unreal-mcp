"""UnrealBridge — TCP client for Unreal Engine 5 Editor communication.

Phase 0: placeholder skeleton. Full implementation in Phase 1.
"""
import asyncio
import contextlib
import logging

from ..constants import (
    CONNECT_TIMEOUT,
    DEFAULT_HOST,
    DEFAULT_PORT,
)
from .state import BridgeState

logger = logging.getLogger(__name__)


class UnrealBridge:
    """TCP client for Unreal Engine 5 Editor communication.

    Phase 1 will subclass HeartbeatMixin, SendPipelineMixin from biome_mcp.
    """

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        project_path: str | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.project_path = project_path
        self.state = BridgeState.DISCONNECTED
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None

    @property
    def is_connected(self) -> bool:
        return self.state == BridgeState.CONNECTED

    async def connect(self) -> None:
        """Attempt TCP connection; raises ConnectionError if unavailable."""
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=CONNECT_TIMEOUT,
            )
            self.state = BridgeState.CONNECTED
            logger.info("UnrealBridge connected to %s:%d", self.host, self.port)
        except (OSError, asyncio.TimeoutError) as exc:
            self.state = BridgeState.DISCONNECTED
            raise ConnectionError(
                f"Unreal Editor not reachable at {self.host}:{self.port}"
            ) from exc

    async def disconnect(self) -> None:
        if self._writer:
            self._writer.close()
            with contextlib.suppress(Exception):
                await self._writer.wait_closed()
        self.state = BridgeState.DISCONNECTED

    async def send(self, cmd: str, args: dict) -> dict:
        """Send a command and return the response dict.

        Phase 1: implement 4-byte BE framing via biome_mcp.transport.framing.
        """
        raise NotImplementedError("Phase 1: wire framing not yet implemented")
