"""Health check for biome-unreal-mcp."""
import asyncio
import sys

from biome_mcp.errors import BiomeError

from .bridge import UnrealBridge
from .constants import DEFAULT_HOST, DEFAULT_PORT


async def _check() -> int:
    bridge = UnrealBridge()
    try:
        await bridge.connect()
        reply = await asyncio.wait_for(bridge.send("ping", {}), timeout=5)
        if not reply.get("ok"):
            print(f"ERR {reply}")
            return 1
        print(f"OK  Unreal Editor reachable at {DEFAULT_HOST}:{DEFAULT_PORT}")
        return 0
    except (BiomeError, OSError, EOFError) as exc:
        print(f"ERR {exc}")
        return 1
    finally:
        await bridge.close()


def run_checks() -> int:
    return asyncio.run(_check())


def main() -> None:
    sys.exit(run_checks())


if __name__ == "__main__":
    main()
