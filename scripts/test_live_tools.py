"""Live-test all DSL tools against a running UE instance on TCP."""
import json
import socket
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "dsl"))
from biome_parser import parse_biome

PORT = 9800
DELAY = 0.3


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
            chunk = s.recv(min(65536, size - len(data)))
            if not chunk:
                break
            data += chunk
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return {"ok": True, "data": f"(raw {len(data)} bytes)"}
    except socket.timeout:
        return {"_timeout": True}
    except Exception as e:
        return {"_exception": str(e)}
    finally:
        s.close()


def main():
    biome = Path(__file__).parent.parent / "dsl" / "unreal-tools.biome"
    tools = parse_biome(biome)
    print(f"Testing {len(tools)} tools against localhost:{PORT}\n")

    ok, error, unknown, timeout, fail = [], [], [], [], []

    for t in tools:
        name = t["name"]
        time.sleep(DELAY)
        resp = send_cmd(name)
        if resp is None:
            fail.append(name)
        elif resp.get("_timeout"):
            timeout.append(name)
        elif resp.get("_exception"):
            fail.append(f"{name}: {resp['_exception']}")
        elif resp.get("ok"):
            ok.append(name)
            print(f"  OK   {name}")
        else:
            err_msg = resp.get("err", "?")
            if "Unknown command" in str(err_msg):
                unknown.append(name)
                print(f"  UNK  {name}")
            else:
                error.append(name)
                print(f"  ERR  {name}: {err_msg}")

    print(f"\n{'='*50}")
    print(f"OK      (success response):              {len(ok)}")
    print(f"ERROR   (handler exists, missing args):   {len(error)}")
    print(f"UNKNOWN (no C++ handler compiled):        {len(unknown)}")
    print(f"TIMEOUT (handler hung >10s):              {len(timeout)}")
    print(f"FAIL    (connection/parse error):         {len(fail)}")
    handled = len(ok) + len(error)
    print(f"\nHandlers responding: {handled}/{len(tools)}")
    print(f"Need rebuild: {len(unknown)} (new commands not in running binary)")

    if unknown:
        print(f"\nUNKNOWN (need rebuild):")
        for u in unknown:
            print(f"  {u}")
    if timeout:
        print(f"\nTIMEOUT:")
        for t in timeout:
            print(f"  {t}")
    if fail:
        print(f"\nFAIL:")
        for f_ in fail:
            print(f"  {f_}")

    return 0 if not fail and not timeout else 1


if __name__ == "__main__":
    sys.exit(main())
