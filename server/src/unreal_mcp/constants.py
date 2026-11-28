"""Unreal MCP server constants — env-driven with generated protocol defaults."""
import os

from .tools._generated_protocol import DEFAULT_PORT as _DEFAULT_PORT
from .tools._generated_protocol import SESSION_TIMEOUT as _SESSION_TIMEOUT

DEFAULT_PORT: int = int(os.environ.get("UNREAL_MCP_PORT", str(_DEFAULT_PORT)))
DEFAULT_HOST: str = os.environ.get("UNREAL_MCP_HOST", "127.0.0.1")
ENGINE: str = "unreal"
SESSION_TIMEOUT: float = float(os.environ.get("UNREAL_MCP_SESSION_TIMEOUT", str(_SESSION_TIMEOUT)))

CONNECT_TIMEOUT: float = float(os.environ.get("UNREAL_MCP_CONNECT_TIMEOUT", "5.0"))
MAX_RETRIES: int = int(os.environ.get("UNREAL_MCP_MAX_RETRIES", "3"))
MIN_RECONNECT_INTERVAL: float = float(os.environ.get("UNREAL_MCP_MIN_RECONNECT_INTERVAL", "5.0"))
STARTUP_GRACE_S: float = float(os.environ.get("UNREAL_MCP_STARTUP_GRACE", "30.0"))
