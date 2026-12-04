"""Wire protocol TDD tests for UnrealBridge.

Phase 0: test file establishes the harness; some tests fail with NotImplementedError.
Phase 1: implement framing in bridge/__init__.py to make them pass.
"""
import asyncio
import pytest

from biome_mcp.errors import BiomeError
from unreal_mcp.bridge import UnrealBridge
from .conftest import mock_tcp_server, MOCK_PORT


# --- Test 1: basic connect + ping ---

@pytest.mark.asyncio
async def test_connect_sends_ping():
    """Bridge connects and can send ping; mock server returns pong."""
    async with mock_tcp_server(
        MOCK_PORT,
        response={"id": "0001", "ok": True, "data": "pong"},
    ):
        bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT)
        await bridge.connect()
        result = await bridge.send("ping", {})
        assert result["data"] == "pong"
        await bridge.disconnect()


@pytest.mark.asyncio
async def test_auto_connect_serializes_concurrent_calls_on_one_socket():
    import json
    from biome_mcp.transport.framing import frame_read, frame_write

    connections = 0

    async def echo_commands(reader, writer):
        nonlocal connections
        connections += 1
        try:
            while True:
                request = json.loads(await frame_read(reader))
                reply = {"id": request["id"], "ok": True, "data": request["cmd"]}
                frame_write(writer, json.dumps(reply).encode())
                await writer.drain()
        except asyncio.IncompleteReadError:
            pass
        finally:
            writer.close()
            await writer.wait_closed()

    async with await asyncio.start_server(echo_commands, "127.0.0.1", 0) as listener:
        bridge = UnrealBridge(port=listener.sockets[0].getsockname()[1], auto_connect=True)
        try:
            replies = await asyncio.gather(bridge.send("first", {}), bridge.send("second", {}))
            assert [reply["data"] for reply in replies] == ["first", "second"]
            assert connections == 1
        finally:
            await bridge.close()


# --- Test 2: project identity mismatch ---

@pytest.mark.asyncio
async def test_project_identity_mismatch_raises():
    """Bridge raises ConnectionError when server returns a different project path."""
    async with mock_tcp_server(
        MOCK_PORT + 1,
        response={"id": "identity", "ok": True, "data": "/other/project/path"},
    ):
        bridge = UnrealBridge(
            host="127.0.0.1",
            port=MOCK_PORT + 1,
            project_path="/expected/path",
        )
        with pytest.raises(BiomeError, match="Refusing Unreal"):
            await bridge.connect()


# --- Test 3: connection refused ---

@pytest.mark.asyncio
async def test_connect_refused_raises_connection_error():
    """Bridge raises BiomeError when no server is listening."""
    bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 2)
    with pytest.raises(BiomeError, match="Unreal Editor not reachable"):
        await bridge.connect()


# --- Test 4: framing round-trip ---

@pytest.mark.asyncio
async def test_framing_round_trip():
    """frame_write + frame_read perform a real encode/decode round-trip."""
    import json
    from biome_mcp.transport.framing import frame_read, frame_write

    payload = {"id": "t1", "cmd": "ping", "args": {}}
    data = json.dumps(payload).encode()

    # Write via library function into an in-memory buffer
    buf = bytearray()

    class _MockWriter:
        def write(self, b: bytes) -> None:
            buf.extend(b)

    frame_write(_MockWriter(), data)

    # Read back via library function using an in-memory StreamReader
    reader = asyncio.StreamReader()
    reader.feed_data(bytes(buf))
    body = await frame_read(reader)

    decoded = json.loads(body)
    assert decoded["cmd"] == "ping"
    assert decoded["id"] == "t1"


# --- Test 5: send before connect ---

@pytest.mark.asyncio
async def test_send_before_connect_raises():
    """send() without connect() raises BiomeError."""
    bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 3)
    with pytest.raises(BiomeError):
        await bridge.send("ping", {})


# --- Test 6: state transitions ---

@pytest.mark.asyncio
async def test_state_disconnected_on_init():
    """Bridge starts DISCONNECTED."""
    from unreal_mcp.bridge.state import BridgeState
    bridge = UnrealBridge()
    assert bridge.state == BridgeState.DISCONNECTED


# --- Test 7: send returns well-formed dict ---

@pytest.mark.asyncio
async def test_send_returns_dict():
    """send() returns a dict with the response fields."""
    async with mock_tcp_server(
        MOCK_PORT + 4,
        response={"id": "r1", "ok": True, "data": {"level": "Main"}},
    ):
        bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 4)
        await bridge.connect()
        result = await bridge.send("get_level", {})
        assert isinstance(result, dict)
        assert result["ok"] is True
        assert result["data"]["level"] == "Main"
        await bridge.disconnect()


# --- Test 8: close sets state to DISCONNECTED ---

@pytest.mark.asyncio
async def test_close_sets_disconnected():
    """close() sets state to DISCONNECTED and clears streams."""
    from unreal_mcp.bridge.state import BridgeState
    async with mock_tcp_server(
        MOCK_PORT + 5,
        response={"id": "r2", "ok": True, "data": "pong"},
    ):
        bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 5)
        await bridge.connect()
        assert bridge.state == BridgeState.CONNECTED
        await bridge.close()
        assert bridge.state == BridgeState.DISCONNECTED
        assert bridge._writer is None


# --- Test 9: reconnect after close ---

@pytest.mark.asyncio
async def test_reconnect_after_close():
    """Bridge reconnects successfully after close(); state is CONNECTED again."""
    from unreal_mcp.bridge.state import BridgeState

    async def one_shot_server(port: int, resp: dict):
        """Context manager that serves exactly one connection."""
        return mock_tcp_server(port, response=resp)

    # First connection
    async with mock_tcp_server(MOCK_PORT + 6, response={"id": "r3", "ok": True, "data": "pong"}):
        bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 6)
        await bridge.connect()
        assert bridge.state == BridgeState.CONNECTED
        await bridge.close()
        assert bridge.state == BridgeState.DISCONNECTED

    # After server is gone, reconnect raises cleanly
    with pytest.raises(BiomeError, match="Unreal Editor not reachable"):
        await bridge.connect()

    # After an error, state stays DISCONNECTED and is_connected is False
    assert bridge.state == BridgeState.DISCONNECTED
    assert not bridge.is_connected


# --- Test 10: constants aligned with protocol (Major fix #1) ---

def test_bridge_constants_match_protocol():
    """bridge/_constants.py must derive its values from _generated_protocol, not hardcode."""
    from unreal_mcp.bridge._constants import _MAX_FRAME_BYTES, _BACKOFF_MIN_S, _BACKOFF_MAX_S
    from unreal_mcp.tools._generated_protocol import (
        MAX_FRAME_BYTES, BACKOFF_MIN_S, BACKOFF_MAX_S,
    )
    assert _MAX_FRAME_BYTES == MAX_FRAME_BYTES, (
        f"_MAX_FRAME_BYTES {_MAX_FRAME_BYTES} != protocol {MAX_FRAME_BYTES}"
    )
    assert _BACKOFF_MIN_S == BACKOFF_MIN_S, (
        f"_BACKOFF_MIN_S {_BACKOFF_MIN_S} != protocol {BACKOFF_MIN_S}"
    )
    assert _BACKOFF_MAX_S == BACKOFF_MAX_S, (
        f"_BACKOFF_MAX_S {_BACKOFF_MAX_S} != protocol {BACKOFF_MAX_S}"
    )


# --- Test T1: BiomeError adoption ---

@pytest.mark.asyncio
async def test_connect_raises_biome_error():
    """Bridge raises BiomeError (not bare ConnectionError) on connection failure."""
    from biome_mcp.errors import BiomeError, ErrorCode
    bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 20)
    with pytest.raises(BiomeError) as exc_info:
        await bridge.connect()
    assert exc_info.value.code == ErrorCode.CONNECTION_LOST


def test_session_timeout_protocol_value_is_300():
    """SESSION_TIMEOUT in _generated_protocol must be 300 (not the stale 120.0)."""
    from unreal_mcp.tools._generated_protocol import SESSION_TIMEOUT
    assert SESSION_TIMEOUT == 300


# --- Test 11: DSL parser handles standalone CATEGORY and SUMMARY (Major fix #2) ---

def test_parser_handles_category_and_summary(parsed_unreal_tools):
    """parse_biome must capture CATEGORY and SUMMARY for each tool."""
    tools = parsed_unreal_tools

    ping = next((t for t in tools if t["name"] == "ping"), None)
    assert ping is not None, "ping tool not found"
    assert ping["category"] == "SYSTEM", f"expected SYSTEM, got {ping['category']!r}"
    assert ping["summary"] != "", "SUMMARY must not be empty"
    assert "pong" in ping["summary"].lower() or "verify" in ping["summary"].lower()
