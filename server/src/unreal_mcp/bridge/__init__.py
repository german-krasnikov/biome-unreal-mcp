"""UnrealBridge — TCP client for Unreal Engine 5 Editor communication."""
import asyncio
import contextlib
import json
import logging
import uuid

from biome_mcp.errors import BiomeError, ErrorCode
from biome_mcp.transport.framing import frame_read, frame_write

try:
    from biome_editor.interfaces import IEditorBridge
except ImportError:
    from abc import ABC as IEditorBridge

from ..constants import (
    CONNECT_TIMEOUT,
    DEFAULT_HOST,
    DEFAULT_PORT,
)
from .state import BridgeState

logger = logging.getLogger(__name__)


class UnrealBridge(IEditorBridge):
    """TCP client for Unreal Engine 5 Editor communication."""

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

    @property
    def connected(self) -> bool:
        return self.is_connected

    @property
    def status(self) -> str:
        return f"UE {self.host}:{self.port} [{self.state.value}]"

    @property
    def transport_status(self) -> str:
        return self.state.value

    async def connect(self) -> None:
        """Attempt TCP connection; raises ConnectionError if unavailable."""
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=CONNECT_TIMEOUT,
            )
        except (OSError, asyncio.TimeoutError) as exc:
            self.state = BridgeState.DISCONNECTED
            raise BiomeError(
                ErrorCode.CONNECTION_LOST,
                f"Unreal Editor not reachable at {self.host}:{self.port}",
            ) from exc

        if self.project_path is not None:
            resp = await self._raw_send("project_path", {})
            if resp.get("data") != self.project_path:
                await self.disconnect()
                raise BiomeError(
                    ErrorCode.CONNECTION_LOST,
                    f"Refusing Unreal: project mismatch "
                    f"(expected {self.project_path!r}, got {resp.get('data')!r})",
                )

        self.state = BridgeState.CONNECTED
        logger.info("UnrealBridge connected to %s:%d", self.host, self.port)

    async def disconnect(self) -> None:
        if self._writer:
            self._writer.close()
            with contextlib.suppress(Exception):
                await self._writer.wait_closed()
        self._reader = None
        self._writer = None
        self.state = BridgeState.DISCONNECTED

    close = disconnect  # alias

    async def _raw_send(self, cmd: str, args: dict) -> dict:
        """Frame + send + receive; does not check connection state."""
        payload = json.dumps({"id": str(uuid.uuid4()), "cmd": cmd, "args": args}).encode()
        frame_write(self._writer, payload)
        await self._writer.drain()
        body = await frame_read(self._reader)
        return json.loads(body)

    async def send(self, cmd: str, args: dict) -> dict:
        """Send a command and return the response dict."""
        if not self.is_connected:
            raise BiomeError(ErrorCode.CONNECTION_LOST, "UnrealBridge is not connected")
        return await self._raw_send(cmd, args)
