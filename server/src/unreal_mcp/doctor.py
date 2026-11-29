"""Health check for biome-unreal-mcp."""
import asyncio
import sys

from .bridge import UnrealBridge
from .constants import DEFAULT_HOST, DEFAULT_PORT


async def _check() -> int:
    bridge = UnrealBridge()
    try:
        await bridge.connect()
        print(f"OK  Unreal Editor reachable at {DEFAULT_HOST}:{DEFAULT_PORT}")
        await bridge.disconnect()
        return 0
    except ConnectionError as exc:
        print(f"ERR {exc}")
        return 1


def main() -> None:
    sys.exit(asyncio.run(_check()))


if __name__ == "__main__":
    main()
