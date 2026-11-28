"""BridgeState enum."""
import enum


class BridgeState(enum.Enum):
    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    FAILED = "failed"
    DORMANT = "dormant"
    WAKING = "waking"
