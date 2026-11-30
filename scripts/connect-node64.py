#!/usr/bin/env python3
"""Save a Node64 API key locally, without displaying it or passing it as an argument."""
import argparse
import getpass
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import socket
import ssl
from urllib.parse import urlsplit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('url', help='Node64-Verwaltung im LAN, z. B. https://192.168.1.2:8080')
args = parser.parse_args()
url = urlsplit(args.url)
if url.scheme != 'https' or not url.hostname or url.username or url.password or url.path not in ('', '/') or url.query or url.fragment:
    parser.error('Eine HTTPS-Adresse ohne Zugangsdaten, Pfad oder Suchparameter verwenden.')
try:
    address = ipaddress.ip_address(url.hostname)
except ValueError:
    parser.error('Bitte die private LAN-IP der Node64-Verwaltung verwenden.')
allowed = [ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]
if address.version != 4 or not any(address in network for network in allowed):
    parser.error('Die Node64-Verwaltung muss im privaten LAN liegen.')
# Pin the exact certificate for the subsequent authenticated API calls.
context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE
with socket.create_connection((url.hostname,url.port or 443),timeout=5) as raw:
    with context.wrap_socket(raw,server_hostname=url.hostname) as tls:
        fingerprint = hashlib.sha256(tls.getpeercert(binary_form=True)).hexdigest()
root = Path(__file__).resolve().parents[1]
secrets = root / '.secrets'
secrets.mkdir(mode=0o700,exist_ok=True)
os.chmod(secrets,0o700)
config_file = secrets / 'node64.json'
if config_file.exists():
    saved = json.loads(config_file.read_text())
    if saved.get('url') == args.url.rstrip('/') and saved.get('certificate_sha256') != fingerprint:
        raise SystemExit('Das Node64-Zertifikat hat sich geändert. Bitte den Fingerabdruck prüfen, bevor der Zugang neu hinterlegt wird.')
print('Node64:',args.url.rstrip('/'))
print('Zertifikat SHA-256:',fingerprint)
key = getpass.getpass('Node64 API-Key (node64_…, Eingabe bleibt unsichtbar): ').strip()
if not key.startswith('node64_') or any(char.isspace() for char in key):
    raise SystemExit('Bitte einen API-Key der Node verwenden; ein MCP-Schlüssel funktioniert für Änderungen nicht.')
old_mask = os.umask(0o077)
try:
    config_file.write_text(json.dumps({'url':args.url.rstrip('/'),'certificate_sha256':fingerprint,'api_key':key})+'\n')
    os.chmod(config_file,0o600)
finally:
    os.umask(old_mask)
print('Zugang ausschließlich lokal unter .secrets/node64.json gespeichert. Der Key wird nicht ausgegeben und nicht auf GitHub hochgeladen.')
