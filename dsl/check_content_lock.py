"""Check committed DSL inputs and outputs without private compiler access."""

import hashlib
import json
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    lock = json.loads((root / "dsl/content-lock.json").read_text())
    if lock["schema"] != 1 or not lock["sources"] or not lock["targets"]:
        raise ValueError("Invalid DSL content lock")

    paths = lock["sources"] | lock["targets"]
    stale = []
    for name, expected in paths.items():
        path = root / name
        if not path.is_file() or "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            stale.append(name)

    if stale:
        for name in stale:
            print(f"stale: {name}")
        print("Regenerate with python3 dsl/generate.py using the pinned local compiler.")
        return 1

    print(f"Verified {len(paths)} committed DSL sources and outputs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
