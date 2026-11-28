"""Shared constants for bridge internals — Unreal tuning."""
from ..constants import STARTUP_GRACE_S

_BACKOFF_MIN_S: float = 5.0
_BACKOFF_MAX_S: float = 60.0
_HARD_DEADLINE_S: float = STARTUP_GRACE_S * 5  # UE editor starts slower
_MAX_FRAME_BYTES: int = 10 * 1024 * 1024
