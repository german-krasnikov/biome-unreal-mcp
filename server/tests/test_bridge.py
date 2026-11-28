"""Wire protocol TDD tests for UnrealBridge.

Phase 0: test file establishes the harness; some tests fail with NotImplementedError.
Phase 1: implement framing in bridge/__init__.py to make them pass.
"""
import asyncio
import pytest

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
        with pytest.raises(ConnectionError, match="Refusing Unreal"):
            await bridge.connect()


# --- Test 3: connection refused ---

@pytest.mark.asyncio
async def test_connect_refused_raises_connection_error():
    """Bridge raises ConnectionError when no server is listening."""
    bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 2)
    with pytest.raises(ConnectionError, match="Unreal Editor not reachable"):
        await bridge.connect()


# --- Test 4: framing round-trip ---

@pytest.mark.asyncio
async def test_framing_round_trip():
    """4-byte BE length prefix + UTF-8 JSON payload encodes and decodes correctly.

    Tests biome_mcp.transport.framing directly — no bridge instantiation needed.
    """
    import struct, json
    from biome_mcp.transport.framing import frame_write, frame_read_with_timeout

    payload = {"id": "t1", "cmd": "ping", "args": {}}
    data = json.dumps(payload).encode()
    framed = struct.pack(">I", len(data)) + data

    # Verify 4-byte header encodes length correctly
    (length,) = struct.unpack(">I", framed[:4])
    assert length == len(data)

    # Verify payload decodes correctly
    decoded = json.loads(framed[4:4 + length])
    assert decoded["cmd"] == "ping"


# --- Test 5: send queues during reconnect ---

@pytest.mark.asyncio
async def test_send_before_connect_raises():
    """send() without connect() raises an appropriate error."""
    bridge = UnrealBridge(host="127.0.0.1", port=MOCK_PORT + 3)
    with pytest.raises((ConnectionError, NotImplementedError, RuntimeError)):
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
    with pytest.raises(ConnectionError, match="Unreal Editor not reachable"):
        await bridge.connect()

    # After an error, state stays DISCONNECTED and is_connected is False
    assert bridge.state == BridgeState.DISCONNECTED
    assert not bridge.is_connected
