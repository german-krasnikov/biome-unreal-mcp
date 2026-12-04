"""Test fixtures for biome-unreal-mcp server tests."""
import asyncio
import contextlib
import json
import os
import struct
import sys
from pathlib import Path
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


@pytest.fixture(scope="session")
def dsl_compiler():
    """Require the sibling private checkout for local-only compiler integration tests."""
    repo = Path(__file__).resolve().parents[2]
    compiler = Path(os.environ.get("BIOME_DSL_ROOT", repo.parent / "biome-dsl"))
    cli = compiler / "implementations/typescript/packages/biome/src/bin.mjs"
    core_helper = repo.parent / "biome-game-engine-core-mcp/dsl/product_codegen.py"
    if not cli.is_file() or not core_helper.is_file():
        pytest.skip("requires the pinned private DSL compiler and sibling editor core checkout")


@pytest.fixture(scope="session")
def parsed_unreal_tools(dsl_compiler):
    dsl_dir = Path(__file__).resolve().parents[2] / "dsl"
    sys.path.insert(0, str(dsl_dir))
    from biome_parser import parse_biome

    return parse_biome(dsl_dir / "unreal-tools.biome")
