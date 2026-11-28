"""Shared constants for bridge internals — derived from protocol single source of truth."""
from ..constants import STARTUP_GRACE_S
from ..tools._generated_protocol import (
    BACKOFF_MAX_S as _BACKOFF_MAX_S,
    BACKOFF_MIN_S as _BACKOFF_MIN_S,
    MAX_FRAME_BYTES as _MAX_FRAME_BYTES,
)

_HARD_DEADLINE_S: float = STARTUP_GRACE_S * 5  # UE editor starts slower
