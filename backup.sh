#!/usr/bin/env bash
# Daily backup of bridge data (no secrets, no venv). Keep last 14.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p backups
STAMP=$(date +%Y%m%d-%H%M%S)
tar -czf "backups/feishu-bridge-$STAMP.tar.gz" \
  --exclude=backups --exclude=venv --exclude=.env --exclude=__pycache__ \
  --exclude=bridge.lock . 2>/dev/null || true
ls -t backups/feishu-bridge-*.tar.gz | tail -n +15 | xargs -r rm -f
echo "backup done: backups/feishu-bridge-$STAMP.tar.gz"
