#!/bin/bash
# Sync BiomeMCP plugin to UE test project, rebuild, restart UE.
# Usage: ./scripts/sync_plugin.sh [--no-restart]
set -euo pipefail

PLUGIN_SRC="$(cd "$(dirname "$0")/.." && pwd)/unreal-plugin"
PROJECT="${UNREAL_MCP_PROJECT:-$(cd "$(dirname "$0")/.." && pwd)/uetestproject}"
UPROJECT="$PROJECT/uetestproject.uproject"
UE_ROOT="${UNREAL_ENGINE_ROOT:-/Users/Shared/Epic Games/UE_5.8}"
UBT="$UE_ROOT/Engine/Build/BatchFiles/RunUBT.sh"
PORT="${UNREAL_MCP_PORT:-9800}"
NO_RESTART="${1:-}"

echo "[sync] Source: $PLUGIN_SRC"
echo "[sync] Target: $PROJECT/Plugins/BiomeMCP"

# 1. Sync source files
rsync -a --delete \
  "$PLUGIN_SRC/Source/" "$PROJECT/Plugins/BiomeMCP/Source/"
cp "$PLUGIN_SRC/BiomeMCP.uplugin" "$PLUGIN_SRC/LICENSE" "$PROJECT/Plugins/BiomeMCP/"
echo "[sync] Files synced"

# 2. Build via UBT (no UBA — symlink-safe)
echo "[sync] Building..."
"$UBT" uetestprojectEditor Mac Development \
  -Project="$UPROJECT" -NoUBA 2>&1 | tail -3

# 3. Restart UE (unless --no-restart)
if [ "$NO_RESTART" = "--no-restart" ]; then
  echo "[sync] Skipping restart (--no-restart). Use Live Coding in UE."
  exit 0
fi

echo "[sync] Restarting UE..."
pkill -f "UnrealEditor.*uetestproject" 2>/dev/null || true
sleep 2

# UE 5.8 on Mac requires launch via UnrealEditor binary with -project flag
"$UE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$UPROJECT" \
  -skipcompile -log &
UE_PID=$!
echo "[sync] UE launched (PID $UE_PID)"

# 4. Wait for TCP on port
echo "[sync] Waiting for port $PORT..."
for i in $(seq 1 60); do
  if lsof -i ":$PORT" 2>/dev/null | grep -q LISTEN; then
    echo "[sync] UE listening on :$PORT"
    break
  fi
  sleep 3
done

# 5. Ping
python3 -c "
import socket, json, struct, sys
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(5)
try:
    s.connect(('127.0.0.1', $PORT))
    cmd = json.dumps({'id':'1','cmd':'ping'}).encode()
    s.sendall(struct.pack('>I', len(cmd)) + cmd)
    hdr = s.recv(4)
    size = struct.unpack('>I', hdr)[0]
    data = s.recv(size)
    resp = json.loads(data)
    if resp.get('ok') and resp.get('data') == 'pong':
        print('[sync] ping → pong ✓')
    else:
        print(f'[sync] ping failed: {resp}', file=sys.stderr)
        sys.exit(1)
except Exception as e:
    print(f'[sync] ping error: {e}', file=sys.stderr)
    sys.exit(1)
finally:
    s.close()
"
echo "[sync] Done"
