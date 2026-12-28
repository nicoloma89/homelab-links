#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v docker >/dev/null && docker compose version >/dev/null 2>&1; then
  if [ -f discovered.json ]; then
    # Put the personal start collection into the data volume before the scanner starts.
    docker compose create
    docker compose cp discovered.json discovery:/data/discovered.json
  fi
  docker compose up -d
  ip=$(hostname -I | awk '{print $1}')
  echo "Homelab: http://$ip (home.lab with matching local DNS)"
  echo "Encrypted: https://$ip:$(docker compose port homelab-home 443 | sed 's/.*://') (self-signed, the browser shows a warning)"
  exit
fi

echo "Homelab with automatic scan: http://$(hostname -I | awk '{print $1}'):8765"
exec python3 -B server/server.py --port 8765
