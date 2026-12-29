#!/bin/sh
# Runs aiosd against the mock model server on a private session bus, then the aios command.
# Copies the tree to a temp dir first, because a shared folder may drop exec bits.
set -e
src=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d); cp -r "$src/aios" "$src/tests" "$work/"; chmod +x "$work/tests/mock-llama-server"
export AIOS_BUS=session AIOS_MODELS_DIR="$work/tests/models" AIOS_LLAMA_SERVER="$work/tests/mock-llama-server" \
       STATE_DIRECTORY="$work/state" PYTHONPATH="$work" LANGUAGE=uz@xorazm PY=${PY:-python3}
mkdir -p "$STATE_DIRECTORY"
timeout 90 dbus-run-session </dev/null -- sh -c '
  $PY -m aios.daemon 2>"$STATE_DIRECTORY/log" & d=$!; sleep 1.5
  echo "--- status"; timeout 20 $PY -m aios.cli status
  echo "--- explain"; timeout 30 $PY -m aios.cli explain "rm -rf ./build"
  echo "--- why (piped)"; echo "Permission denied (publickey)." | timeout 30 $PY -m aios.cli why
  echo "--- intent"; timeout 30 $PY -c "from aios.client import Assistant; print(Assistant().ask_sync([{\"role\":\"user\",\"content\":\"ovozni kötär\"}], \"uz@xorazm\", \"intent\"))"
  echo "--- status after"; timeout 20 $PY -m aios.cli status
  kill $d; sleep 0.5; echo "--- daemon log"; cat "$STATE_DIRECTORY/log"'
echo "--- damaged model is refused"
printf x >> "$work/tests/models/test.gguf"
timeout 60 dbus-run-session </dev/null -- sh -c '$PY -m aios.daemon 2>/dev/null & d=$!; sleep 1.5; timeout 20 $PY -m aios.cli ask salom; kill $d' || true
rm -r "$work"
