#!/usr/bin/env bash
# Token wird verdeckt eingelesen und ausschließlich lokal gespeichert.
set -euo pipefail
cd "$(dirname "$0")"
if [ "$#" -ne 3 ]; then
  echo "Aufruf: $0 <Domain> <LAN-IP-des-Servers> <LAN-CIDR>" >&2
  exit 1
fi
python3 - "$1" "$2" "$3" <<'PY'
import ipaddress,re,sys
from pathlib import Path
hostname, address, cidr = sys.argv[1:]
if not re.fullmatch(r'(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}',hostname):
    raise SystemExit('Bitte eine gültige eigene Domain angeben.')
network=ipaddress.ip_network(cidr,strict=False)
ip=ipaddress.ip_address(address)
ranges=[ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]
if network.version!=4 or not any(network.subnet_of(n) for n in ranges) or ip not in network:
    raise SystemExit('Bitte eine private IPv4-Adresse innerhalb des angegebenen LAN-Netzes verwenden.')
values={'TLS_DOMAIN':hostname,'HTTPS_BIND_ADDRESS':str(ip),'HTTP_BIND_ADDRESS':str(ip),'LAN_CIDR':str(network)}
p=Path('.env')
lines=p.read_text().splitlines() if p.exists() else []
lines=[line for line in lines if line.partition('=')[0] not in values]
p.write_text('\n'.join(lines+[f'{k}={v}' for k,v in values.items()])+'\n')
PY
umask 077
mkdir -p .secrets
if [ ! -s .secrets/cloudflare.env ]; then
  echo "Cloudflare-Token: Zone:Read + DNS:Edit, nur für die gewählte Domain."
  read -rsp "API-Token (Eingabe bleibt unsichtbar): " homelab_dns_token
  echo
  if [ -z "$homelab_dns_token" ]; then
    echo "Kein Token eingegeben." >&2
    exit 1
  fi
  printf 'CLOUDFLARE_API_TOKEN=%s\n' "$homelab_dns_token" > .secrets/cloudflare.env
  unset homelab_dns_token
fi
chmod 600 .secrets/cloudflare.env
exec docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
