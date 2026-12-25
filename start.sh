#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v docker >/dev/null && docker compose version >/dev/null 2>&1; then
  if [ -f discovered.json ]; then
    # Persönliche Startsammlung ins Daten-Volume legen, bevor der Suchdienst startet.
    docker compose create
    docker compose cp discovered.json discovery:/data/discovered.json
  fi
  docker compose up -d
  ip=$(hostname -I | awk '{print $1}')
  echo "Homelab: http://$ip (home.lab bei passendem lokalen DNS)"
  echo "Verschlüsselt: https://$ip:$(docker compose port homelab-home 443 | sed 's/.*://') (selbst signiert, der Browser warnt)"
  exit
fi

echo "Homelab mit automatischer Suche: http://$(hostname -I | awk '{print $1}'):8765"
exec python3 -B server/server.py --port 8765
