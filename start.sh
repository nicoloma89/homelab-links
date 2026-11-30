#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f discovered.json ]; then
  cp discovered.example.json discovered.json
fi

if command -v docker >/dev/null && docker compose version >/dev/null 2>&1; then
  echo "Homelab: http://$(hostname -I | awk '{print $1}') (home.lab bei passendem lokalen DNS)"
  if [ -s .secrets/cloudflare.env ]; then
    exec docker compose -f docker-compose.yml -f docker-compose.https.yml up -d
  fi
  exec docker compose up -d
fi

echo "Homelab mit automatischer Suche: http://$(hostname -I | awk '{print $1}'):8765"
exec python3 -B server.py --port 8765
