"""Test fixtures for biome-unreal-mcp server tests."""
import asyncio
import contextlib
import json
import struct
from typing import AsyncGenerator

import pytest


def _frame(payload: dict) -> bytes:
    data = json.dumps(payload).encode()
    return struct.pack(">I", len(data)) + data


@contextlib.asynccontextmanager
async def mock_tcp_server(port: int, response: dict):
    """Minimal async TCP server that returns a preset JSON response to any frame."""
    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            header = await asyncio.wait_for(reader.readexactly(4), timeout=2.0)
            (length,) = struct.unpack(">I", header)
            await reader.readexactly(length)
            writer.write(_frame(response))
            await writer.drain()
        except (asyncio.IncompleteReadError, asyncio.TimeoutError, ConnectionResetError):
            pass
        finally:
            writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", port)
    try:
        yield server
    finally:
        server.close()
        with contextlib.suppress(Exception):
            await asyncio.wait_for(server.wait_closed(), timeout=3.0)


MOCK_PORT = 19700  # test-only port, away from default 9700
