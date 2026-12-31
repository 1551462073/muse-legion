#!/usr/bin/env bash
# Supervisor: keep exactly one bridge.py alive, restart with backoff.
set -u
cd "$(dirname "$0")"
exec 9>bridge.lock
if ! flock -n 9; then
  echo "supervisor already running"
  exit 0
fi
delay=2
while true; do
  echo "[supervisor] starting bridge $(date '+%F %T')" >> bridge.log
  ./venv/bin/python bridge.py >> bridge.log 2>&1
  echo "[supervisor] bridge exited code=$? $(date '+%F %T'), restart in ${delay}s" >> bridge.log
  sleep "$delay"
  delay=$(( delay < 60 ? delay * 2 : 60 ))
done
