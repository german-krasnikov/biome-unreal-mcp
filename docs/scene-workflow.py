"""Create and verify an unsaved camera-blocking fixture in a disposable Unreal project."""
import argparse
import json
import socket
import struct
import uuid

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("task", choices=["start", "place", "exit", "light", "review"])
parser.add_argument("--port", type=int, default=9800)
args = parser.parse_args()


def request(cmd, values=None, *, read_only=False):
    """Retry reads on transport failure, never automatically retry editor writes."""
    body = json.dumps({"id": str(uuid.uuid4()), "cmd": cmd, "args": values or {}}).encode()
    for attempt in range(5 if read_only else 1):
        try:
            with socket.create_connection(("127.0.0.1", args.port), timeout=5) as conn:
                conn.sendall(struct.pack(">I", len(body)) + body)
                with conn.makefile("rb") as stream:
                    size = struct.unpack(">I", stream.read(4))[0]
                    reply = json.loads(stream.read(size))
            if not reply.get("ok"):
                raise RuntimeError(f"{cmd}: {reply}")
            return reply["data"]
        except (OSError, struct.error):
            if attempt == (4 if read_only else 0):
                raise
    raise AssertionError("unreachable")


expected_project = request("get_version", read_only=True)
if not expected_project.endswith(" project:uetestproject"):
    raise SystemExit("Open the disposable bundled uetestproject before running this example.")

start = "Biome_Demo_ShotStart"
end = "Biome_Demo_ShotExit"
light = "Biome_Demo_StageLight"


def check(label, cls, position):
    result = request("get_actor", {"label": label}, read_only=True)
    loc = ",".join(f"{n:.1f}" for n in position)
    assert f"Label:{label} Class:{cls} Loc:{loc} " in result, result
    print(result)


if args.task == "start":
    request("create_actor", {"class_name": "TargetPoint", "label": start})
    check(start, "TargetPoint", (0, 0, 0))
elif args.task == "place":
    request("set_transform", {"label": start, "location": [150, -100, 120], "rotation": [0, 45, 0]})
    check(start, "TargetPoint", (150, -100, 120))
elif args.task == "exit":
    request("create_actor", {"class_name": "TargetPoint", "label": end})
    request("set_transform", {"label": end, "location": [450, 100, 120], "rotation": [0, 45, 0]})
    check(end, "TargetPoint", (450, 100, 120))
elif args.task == "light":
    request("create_actor", {"class_name": "PointLight", "label": light})
    request("set_transform", {"label": light, "location": [300, 0, 280]})
    check(light, "PointLight", (300, 0, 280))
else:
    check(start, "TargetPoint", (150, -100, 120))
    check(end, "TargetPoint", (450, 100, 120))
    check(light, "PointLight", (300, 0, 280))
    print("3/3 staged actors verified. The demo did not save the level.")
