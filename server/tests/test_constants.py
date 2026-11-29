"""Protocol constants tests — values, env overrides, DSL consistency."""
from __future__ import annotations

import os
from unittest.mock import patch

import pytest


class TestDefaultValues:
    def test_default_port(self):
        from unreal_mcp.constants import DEFAULT_PORT
        assert DEFAULT_PORT == 9800

    def test_default_host(self):
        from unreal_mcp.constants import DEFAULT_HOST
        assert DEFAULT_HOST == "127.0.0.1"

    def test_engine_name(self):
        from unreal_mcp.constants import ENGINE
        assert ENGINE == "unreal"

    def test_connect_timeout_positive(self):
        from unreal_mcp.constants import CONNECT_TIMEOUT
        assert CONNECT_TIMEOUT > 0

    def test_max_retries_positive(self):
        from unreal_mcp.constants import MAX_RETRIES
        assert MAX_RETRIES > 0

    def test_session_timeout_positive(self):
        from unreal_mcp.constants import SESSION_TIMEOUT
        assert SESSION_TIMEOUT > 0

    def test_startup_grace_positive(self):
        from unreal_mcp.constants import STARTUP_GRACE_S
        assert STARTUP_GRACE_S > 0


class TestProtocolConstants:
    def test_protocol_default_port(self):
        from unreal_mcp.tools._generated_protocol import DEFAULT_PORT
        assert DEFAULT_PORT == 9800

    def test_protocol_engine(self):
        from unreal_mcp.tools._generated_protocol import ENGINE
        assert ENGINE == "unreal"

    def test_protocol_version(self):
        from unreal_mcp.tools._generated_protocol import PROTOCOL_VERSION
        assert PROTOCOL_VERSION == "1.0"

    def test_protocol_max_frame(self):
        from unreal_mcp.tools._generated_protocol import MAX_FRAME_BYTES
        assert MAX_FRAME_BYTES > 0

    def test_protocol_heartbeat_interval(self):
        from unreal_mcp.tools._generated_protocol import HEARTBEAT_INTERVAL_S
        assert HEARTBEAT_INTERVAL_S > 0

    def test_protocol_port_scan(self):
        from unreal_mcp.tools._generated_protocol import PORT_SCAN_START, PORT_SCAN_END
        assert PORT_SCAN_START == 9801
        assert PORT_SCAN_END == 9899
        assert PORT_SCAN_START < PORT_SCAN_END
