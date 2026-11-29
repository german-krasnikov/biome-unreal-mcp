"""Live-test all DSL tools against a running UE instance on TCP."""
import json
import socket
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "dsl"))
from biome_parser import parse_biome

PORT = 9800


def send_cmd(cmd, args=None):
    payload = json.dumps({"id": "1", "cmd": cmd, **(args or {})}).encode()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(10)
    try:
        s.connect(("127.0.0.1", PORT))
        s.sendall(struct.pack(">I", len(payload)) + payload)
        hdr = b""
        while len(hdr) < 4:
            chunk = s.recv(4 - len(hdr))
            if not chunk:
                return None
            hdr += chunk
        size = struct.unpack(">I", hdr)[0]
        data = b""
        while len(data) < size:
            chunk = s.recv(size - len(data))
            if not chunk:
                break
            data += chunk
        return json.loads(data)
    except Exception as e:
        return {"_exception": str(e)}
    finally:
        s.close()


def main():
    biome = Path(__file__).parent.parent / "dsl" / "unreal-tools.biome"
    tools = parse_biome(biome)
    print(f"Testing {len(tools)} tools against localhost:{PORT}\n")

    ok, error, missing, timeout = [], [], [], []

    for t in tools:
        name = t["name"]
        resp = send_cmd(name)
        if resp is None:
            missing.append(name)
        elif "_exception" in resp:
            ex = resp["_exception"]
            if "timed out" in ex:
                timeout.append(name)
            else:
                missing.append(f"{name}: {ex}")
        elif resp.get("ok"):
            ok.append(name)
            print(f"  OK   {name}")
        else:
            error.append(name)
            print(f"  ERR  {name}: {resp.get('err', '?')}")

    print(f"\n{'='*50}")
    print(f"OK      (handler responds with ok):    {len(ok)}")
    print(f"ERROR   (handler exists, missing args): {len(error)}")
    print(f"TIMEOUT (handler hung):                 {len(timeout)}")
    print(f"MISSING (no handler / connection fail): {len(missing)}")
    handled = len(ok) + len(error)
    print(f"\nTotal handled: {handled}/{len(tools)}")

    if timeout:
        print(f"\nTIMEOUT:")
        for t in timeout:
            print(f"  {t}")

    if missing:
        print(f"\nMISSING:")
        for m in missing:
            print(f"  {m}")

    return 0 if not missing and not timeout else 1


if __name__ == "__main__":
    sys.exit(main())
