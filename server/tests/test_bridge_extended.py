"""Extended bridge tests — error handling, state, framing."""
from __future__ import annotations

import json
import struct

import pytest

from unreal_mcp.bridge import UnrealBridge
from unreal_mcp.bridge.state import BridgeState
from unreal_mcp.constants import DEFAULT_HOST, DEFAULT_PORT


class TestBridgeInit:
    def test_defaults(self):
        b = UnrealBridge()
        assert b.host == DEFAULT_HOST
        assert b.port == DEFAULT_PORT
        assert b.state == BridgeState.DISCONNECTED

    def test_custom_host_port(self):
        b = UnrealBridge(host="10.0.0.1", port=9900)
        assert b.host == "10.0.0.1"
        assert b.port == 9900

    def test_project_path(self):
        b = UnrealBridge(project_path="/path/to/project")
        assert b.project_path == "/path/to/project"

    def test_initial_state_disconnected(self):
        b = UnrealBridge()
        assert not b.is_connected
        assert not b.connected

    def test_status_string(self):
        b = UnrealBridge()
        assert "disconnected" in b.status.lower() or "DISCONNECTED" in b.status

    def test_transport_status(self):
        b = UnrealBridge()
        assert b.transport_status == BridgeState.DISCONNECTED.value


class TestBridgeState:
    def test_enum_values(self):
        assert BridgeState.DISCONNECTED.value == "disconnected"
        assert BridgeState.CONNECTED.value == "connected"

    def test_all_states_exist(self):
        states = [s.value for s in BridgeState]
        assert "disconnected" in states
        assert "connected" in states


class TestBridgeErrors:
    @pytest.mark.asyncio
    async def test_send_while_disconnected_raises(self):
        b = UnrealBridge()
        with pytest.raises(Exception):
            await b.send("ping", {})

    @pytest.mark.asyncio
    async def test_connect_refused(self):
        b = UnrealBridge(port=19999)
        with pytest.raises((ConnectionError, OSError)):
            await b.connect()
        assert b.state == BridgeState.DISCONNECTED

    @pytest.mark.asyncio
    async def test_disconnect_idempotent(self):
        b = UnrealBridge()
        await b.disconnect()
        await b.disconnect()
        assert b.state == BridgeState.DISCONNECTED

    def test_close_alias(self):
        assert UnrealBridge.close is UnrealBridge.disconnect


class TestBridgeFraming:
    def test_frame_format(self):
        payload = json.dumps({"id": "1", "cmd": "ping"}).encode()
        frame = struct.pack(">I", len(payload)) + payload
        assert len(frame) == 4 + len(payload)
        length = struct.unpack(">I", frame[:4])[0]
        assert length == len(payload)
        assert json.loads(frame[4:]) == {"id": "1", "cmd": "ping"}


class TestBridgeProjectIdentity:
    def test_project_path_stored(self):
        b = UnrealBridge(project_path="/expected/path")
        assert b.project_path == "/expected/path"

    def test_no_project_path_by_default(self):
        b = UnrealBridge()
        assert b.project_path is None
