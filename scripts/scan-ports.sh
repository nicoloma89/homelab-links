#!/usr/bin/env bash
# Einmalige vollständige LAN-Suche; das Dashboard scannt auch selbst regelmäßig.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 -B server/server.py --once "$@"
