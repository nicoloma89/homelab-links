#!/usr/bin/env bash
# Scans the LAN once; the dashboard also scans regularly on its own.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 -B server/server.py --once "$@"
