#!/usr/bin/env python3
"""Local web-interface discovery and the Homelab dashboard. No dependencies."""

import argparse
import concurrent.futures
import copy
import http.client
from html.parser import HTMLParser
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import secrets
import socket
import ssl
import struct
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parent
DEFAULT_PORTS = "80,443,81,3000,3080,3081,3082,4568,5000,5678,8000,8006,8007,8070,8080,8081,8082,8090,8123,8443,8888,8971,9000,9090,9443,18080"
PRIVATE_RANGES = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
LOG = logging.getLogger("homelab")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def validate_network(value):
    network = ipaddress.ip_network(value, strict=False)
    if network.version != 4 or not any(network.subnet_of(n) for n in PRIVATE_RANGES):
        raise ValueError("Nur ein privates IPv4-Netz ist erlaubt.")
    if network.num_addresses > 1024:
        raise ValueError("Das Suchnetz darf höchstens 1024 Adressen enthalten (/22 oder kleiner).")
    return network


def endpoint_key(url):
    parsed = urlsplit(url)
    return (parsed.hostname or "", parsed.port or (443 if parsed.scheme == "https" else 80))


def read_dns_name(data, offset, seen=None):
    """Decode a DNS name, including compressed PTR answers, with loop bounds."""
    seen = set() if seen is None else seen
    labels = []
    while True:
        if offset in seen or offset >= len(data):
            raise ValueError("Invalid DNS name")
        seen.add(offset)
        length = data[offset]
        offset += 1
        if length == 0:
            return ".".join(labels), offset
        if length & 0xC0 == 0xC0:
            pointer = ((length & 0x3F) << 8) | data[offset]
            suffix, _ = read_dns_name(data, pointer, seen)
            return ".".join(labels + [suffix]), offset + 1
        if length > 63 or offset + length > len(data):
            raise ValueError("Invalid DNS label")
        labels.append(data[offset:offset + length].decode("ascii", errors="replace"))
        offset += length


def dns_servers(network):
    servers = []
    configured = os.environ.get("DISCOVERY_DNS", "")
    if configured:
        servers.extend(configured.split(","))
    else:
        try:
            for line in Path("/etc/resolv.conf").read_text().splitlines():
                if line.startswith("nameserver "):
                    servers.append(line.split()[1])
        except OSError:
            pass
        servers.append(str(network.network_address + 1))
    return list(dict.fromkeys(s.strip() for s in servers if s.strip()))[:3]


def reverse_dns(ip, servers, timeout=0.5):
    name = ipaddress.ip_address(ip).reverse_pointer
    question = b"".join(bytes([len(part)]) + part.encode("ascii") for part in name.split(".")) + b"\0" + struct.pack("!HH", 12, 1)
    for server in servers:
        request_id = secrets.randbelow(65536)
        packet = struct.pack("!HHHHHH", request_id, 0x0100, 1, 0, 0, 0) + question
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(timeout)
                sock.connect((server, 53))
                sock.send(packet)
                data = sock.recv(4096)
            response_id, flags, questions, answers, _, _ = struct.unpack_from("!HHHHHH", data)
            if response_id != request_id or flags & 0xF or not flags & 0x8000:
                continue
            offset = 12
            for _ in range(questions):
                _, offset = read_dns_name(data, offset)
                offset += 4
            for _ in range(answers):
                _, offset = read_dns_name(data, offset)
                record_type, _, _, length = struct.unpack_from("!HHIH", data, offset)
                offset += 10
                if record_type == 12:
                    hostname, _ = read_dns_name(data, offset)
                    return hostname[:253]
                offset += length
        except (OSError, ValueError, IndexError, struct.error):
            continue
    return ""


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.parts.append(data)


def probe(ip, port, timeout=0.4, path="/"):
    """Verify HTTP, following at most three redirects on this exact endpoint."""
    scheme = "https" if port in (443, 8006, 8007, 8443, 9443) else "http"
    suffix = "" if (scheme, port) in (("http", 80), ("https", 443)) else f":{port}"
    base_url = f"{scheme}://{ip}{suffix}"
    request_path = path
    connection = None
    try:
        for attempt in range(4):
            if scheme == "https":
                # LAN appliances commonly use self-signed certificates. No credentials sent.
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                connection = http.client.HTTPSConnection(ip, port, timeout=timeout, context=context)
            else:
                connection = http.client.HTTPConnection(ip, port, timeout=timeout)
            connection.connect()
            connection.sock.settimeout(1.5)
            connection.request("GET", request_path, headers={"User-Agent": "Homelab-Discovery/1.0", "Accept": "text/html,application/json", "Connection": "close"})
            response = connection.getresponse()
            if response.getheader("X-Homelab-Dashboard") == "1":
                return None
            location = response.getheader("Location", "")
            redirect = urlsplit(urljoin(base_url + request_path, location))
            if attempt < 3 and response.status in (301, 302, 303, 307, 308) and location and redirect.scheme == scheme and endpoint_key(redirect.geturl()) == (ip, port):
                request_path = redirect.path or "/"
                if redirect.query:
                    request_path += "?" + redirect.query
                connection.close()
                continue
            try:
                body = response.read(32768).decode("utf-8", errors="replace")
            except (OSError, http.client.HTTPException):
                body = ""  # HTTP headers already confirm an interface.
            parser = TitleParser()
            parser.feed(body)
            title = re.sub(r"\s+", " ", "".join(parser.parts)).strip()[:160]
            return {"ip": ip, "port": port, "url": base_url, "title": title, "httpStatus": response.status, "fingerprint": (title + " " + body[:16000]).lower()}
    except (OSError, ssl.SSLError, http.client.HTTPException, ValueError):
        return None
    finally:
        if connection:
            connection.close()


FINGERPRINTS = [
    ("frigate", "Frigate", "📹", "Kameras", "Kamera", "Kamera Video NVR"),
    ("preismonitor", "Preismonitor", "📊", "Geschäftlich", "Projekt", "Preise Monitoring"),
    ("esphome", "ESPHome", "🔌", "Smart Home", "ESP", "ESP Sensor Smart Home"),
    ("tasmota", "Tasmota", "🔌", "Smart Home", "ESP", "ESP Sensor Smart Home"),
    ("esp easy", "ESP Easy", "🔌", "Smart Home", "ESP", "ESP Sensor"),
    ("espeasy", "ESP Easy", "🔌", "Smart Home", "ESP", "ESP Sensor"),
    ("wled", "WLED", "💡", "Smart Home", "ESP", "ESP Licht LED"),
    ("shelly", "Shelly", "🔌", "Smart Home", "Smart Home", "Schalter Energie"),
    ("home assistant", "Home Assistant", "🏠", "Smart Home", "Smart Home", "Automation Sensoren"),
    ("pi-hole", "Pi-hole", "🛡️", "Netzwerk", "Netzwerk", "DNS Werbeblocker"),
    ("portainer", "Portainer", "🐳", "Infra", "Server", "Docker Container"),
    ("paperless", "Paperless", "📄", "Geschäftlich", "Dienst", "Dokumente Archiv"),
    ("proxmox", "Proxmox", "🖥️", "Infra", "Server", "Virtualisierung Backup"),
    ("nextcloud", "Nextcloud", "☁️", "Privat", "Dienst", "Cloud Dateien"),
    ("open webui", "Open WebUI", "💬", "Infra", "Dienst", "KI Chat Modelle"),
    ("nginx proxy manager", "Nginx Proxy Manager", "🔀", "Netzwerk", "Netzwerk", "Proxy Domains"),
    ("openmediavault", "OMV", "🗄️", "Infra", "Server", "NAS Speicher"),
    ("fritz!box", "FRITZ!Box", "📶", "Netzwerk", "Netzwerk", "Router WLAN"),
]


def identify(result, hostname, hints):
    result = dict(result)
    fingerprint = result.pop("fingerprint", "")
    hint = hints.get(endpoint_key(result["url"]), {})
    short_name = re.sub(r"\.(fritz\.box|local|lan)$", "", hostname, flags=re.I)
    title = result["title"]
    generic_title = not title or re.search(r"^(\d{3}\b|error|not found|welcome to nginx|index of|login|sign in)", title, re.I)
    name = title if not generic_title else (f"{short_name} · {result['port']}" if short_name and result["port"] not in (80, 443) else short_name or "Weboberfläche")
    details = {"name": name, "emoji": "🌐", "group": "Sonstiges", "kind": "Weboberfläche", "tags": "", "description": title if not generic_title else ""}
    for token, label, emoji, group, kind, tags in FINGERPRINTS:
        if token in fingerprint:
            details.update(name=short_name if kind in ("ESP", "Kamera", "Smart Home") and short_name else label, emoji=emoji, group=group, kind=kind, tags=tags)
            break
    else:
        if re.search(r"(^|[\s_-])(esp|espressif)", fingerprint + " " + hostname.lower()):
            details.update(name=short_name or name, emoji="🔌", group="Smart Home", kind="ESP", tags="ESP Sensor Smart Home")
        if hostname.lower().startswith("shelly"):
            details.update(name=short_name or name, emoji="🔌", group="Smart Home", kind="Smart Home", tags="Shelly Schalter Energie")
        if "cam" in hostname.lower():
            details.update(name=short_name or name, emoji="📹", group="Kameras", kind="Kamera", tags="ESP Kamera Video")
    for key in ("name", "emoji", "group", "subgroup", "description", "tags"):
        if hint.get(key):
            details[key] = hint[key]
    if hint.get("name"):
        details["kind"] = "Dienst" if hint.get("group") in ("Privat", "Geschäftlich") else details["kind"]
    if hint.get("url"):
        details["url"] = hint["url"]
    return {**result, **details, "hostname": hostname, "id": f"{result['ip']}:{result['port']}", "online": True}


class Discovery:
    def __init__(self, network, ports, interval=300, state_path=None, hints_path=None, timeout=0.4):
        self.network = validate_network(network)
        self.ports = sorted(set(int(p) for p in ports))
        if not self.ports or len(self.ports) > 64 or any(p < 1 or p > 65535 for p in self.ports):
            raise ValueError("Zwischen 1 und 64 gültige Ports angeben.")
        self.interval = max(60, interval)
        self.timeout = max(0.1, min(timeout, 3))
        self.state_path = Path(state_path) if state_path else None
        self.hints = {}
        self.lock = threading.Lock()
        self.status = {"network": str(self.network), "ports": self.ports, "interval": self.interval, "scanning": False, "startedAt": None, "lastScan": None, "nextScan": None, "checked": 0, "total": 0, "error": None, "services": []}
        if hints_path:
            try:
                for entry in json.loads(Path(hints_path).read_text()):
                    if isinstance(entry, dict) and entry.get("url"):
                        self.hints[endpoint_key(entry["url"])] = entry
            except (OSError, ValueError, TypeError):
                LOG.warning("Vorhandene Scan-Hinweise konnten nicht gelesen werden.")
        if self.state_path and self.state_path.exists():
            try:
                saved = json.loads(self.state_path.read_text())
                if saved.get("network") == str(self.network):
                    self.status.update(services=saved.get("services", []), lastScan=saved.get("lastScan"))
            except (OSError, ValueError, TypeError, AttributeError):
                LOG.warning("Gespeicherter Scan konnte nicht gelesen werden.")

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.status)

    def start_scan(self):
        with self.lock:
            if self.status["scanning"]:
                return False
            self.status.update(scanning=True, startedAt=now(), checked=0, total=len(list(self.network.hosts())) * len(self.ports), error=None)
        threading.Thread(target=self._scan, daemon=True, name="discovery-scan").start()
        return True

    def _scan(self):
        try:
            found = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=48) as pool:
                futures = [pool.submit(probe, str(ip), port, self.timeout, urlsplit(self.hints.get((str(ip), port), {}).get("url", "/")).path or "/") for ip in self.network.hosts() for port in self.ports]
                for future in concurrent.futures.as_completed(futures):
                    result = future.result()
                    if result:
                        found.append(result)
                    with self.lock:
                        self.status["checked"] += 1
            addresses = {s["ip"] for s in found}
            servers = dns_servers(self.network)
            with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
                names = dict(zip(addresses, pool.map(lambda ip: reverse_dns(ip, servers), addresses)))
            completed = now()
            old = {s["id"]: s for s in self.snapshot()["services"]}
            current = {}
            for result in found:
                service = identify(result, names.get(result["ip"], ""), self.hints)
                service.update(firstSeen=old.get(service["id"], {}).get("firstSeen", completed), lastSeen=completed)
                current[service["id"]] = service
            # Retain missing devices so temporary outages don't erase a discovery.
            for identity, service in old.items():
                if identity not in current:
                    current[identity] = {**service, "online": False}
            services = sorted(current.values(), key=lambda s: (int(ipaddress.ip_address(s["ip"])), s["port"]))
            with self.lock:
                self.status.update(services=services, lastScan=completed, nextScan=time.time() + self.interval)
            if self.state_path:
                self.state_path.parent.mkdir(parents=True, exist_ok=True)
                temporary = self.state_path.with_suffix(".tmp")
                temporary.write_text(json.dumps(self.snapshot(), ensure_ascii=False, indent=2) + "\n")
                temporary.replace(self.state_path)
            LOG.info("Scan abgeschlossen: %s Weboberflächen auf %s Geräten", len(found), len(addresses))
        except Exception:
            LOG.exception("Netzwerksuche fehlgeschlagen")
            with self.lock:
                self.status["error"] = "Die Netzwerksuche ist fehlgeschlagen. Bitte die Server-Logs prüfen."
                self.status["nextScan"] = time.time() + self.interval
        finally:
            with self.lock:
                self.status["scanning"] = False

    def schedule(self):
        def loop():
            while True:
                state = self.snapshot()
                if not state["scanning"] and (state["nextScan"] is None or time.time() >= state["nextScan"]):
                    self.start_scan()
                time.sleep(2)
        threading.Thread(target=loop, daemon=True, name="discovery-schedule").start()


class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, discovery):
        super().__init__(address, DashboardHandler)
        self.discovery = discovery


class DashboardHandler(BaseHTTPRequestHandler):
    def reply(self, status, content, content_type="application/json; charset=utf-8"):
        data = content.encode("utf-8") if isinstance(content, str) else content
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Homelab-Dashboard", "1")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/health":
            self.reply(200, '{"ok":true}')
        elif path == "/api/config":
            try:
                defaults = json.loads((ROOT / "discovered.json").read_text())
                if not isinstance(defaults, list):
                    defaults = []
            except (OSError, ValueError):
                defaults = []
            self.reply(200, json.dumps({"defaultLinks": defaults}, ensure_ascii=False))
        elif path == "/api/discovery":
            self.reply(200, json.dumps(self.server.discovery.snapshot(), ensure_ascii=False))
        else:
            files = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/styles.css": ("styles.css", "text/css"), "/discovered.json": ("discovered.json", "application/json"), "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"), "/sw.js": ("sw.js", "text/javascript"), "/pwa.js": ("pwa.js", "text/javascript"), "/icons/app-192.png": ("icons/app-192.png", "image/png"), "/icons/app-512.png": ("icons/app-512.png", "image/png"), "/icons/app.svg": ("icons/app.svg", "image/svg+xml")}
            if path not in files:
                self.reply(404, '{"error":"Nicht gefunden"}')
                return
            filename, content_type = files[path]
            try:
                self.reply(200, (ROOT / filename).read_bytes(), (content_type if content_type == "image/png" else content_type + "; charset=utf-8"))
            except OSError:
                self.reply(404, '{"error":"Datei nicht gefunden"}')

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        if urlsplit(self.path).path != "/api/scan":
            self.reply(404, '{"error":"Nicht gefunden"}')
            return
        # Same-origin browser requests only; prevents third-party sites triggering scans.
        origin = self.headers.get("Origin")
        if self.headers.get("X-Homelab-Request") != "1" or (origin and urlsplit(origin).netloc != self.headers.get("Host")):
            self.reply(403, '{"error":"Anfrage nicht erlaubt"}')
            return
        started = self.server.discovery.start_scan()
        self.reply(202 if started else 200, json.dumps({"started": started, **self.server.discovery.snapshot()}))

    def log_message(self, fmt, *args):
        if self.path not in ("/api/health", "/api/discovery"):
            LOG.info("%s %s", self.client_address[0], fmt % args)


def load_local_environment():
    """Use checkout-local settings without executing shell code or overriding env."""
    try:
        lines = (ROOT / ".env").read_text().splitlines()
    except OSError:
        return
    for line in lines:
        key, separator, value = line.strip().partition("=")
        if separator and (key.startswith("DISCOVERY_") or key in ("PORT", "BIND_HOST")):
            os.environ.setdefault(key, value.strip().strip("\"'"))


def main():
    load_local_environment()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.environ.get("BIND_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    parser.add_argument("--network", default=os.environ.get("DISCOVERY_NETWORK", "192.168.1.0/24"))
    parser.add_argument("--ports", default=os.environ.get("DISCOVERY_PORTS", DEFAULT_PORTS))
    parser.add_argument("--interval", type=int, default=int(os.environ.get("DISCOVERY_INTERVAL", "300")))
    parser.add_argument("--timeout", type=float, default=float(os.environ.get("DISCOVERY_TIMEOUT", "0.4")))
    parser.add_argument("--state", default=os.environ.get("DISCOVERY_STATE", str(ROOT / ".data" / "discovery.json")))
    parser.add_argument("--once", action="store_true", help="Einmal scannen und die Dienstliste als JSON ausgeben")
    parser.add_argument("--output", default=str(ROOT / "discovered.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        discovery = Discovery(args.network, args.ports.split(","), args.interval, None if args.once else args.state, ROOT / "discovered.json", args.timeout)
    except ValueError as error:
        parser.error(str(error))
    if args.once:
        discovery.start_scan()
        while discovery.snapshot()["scanning"]:
            time.sleep(0.1)
        snapshot = discovery.snapshot()
        if snapshot["error"]:
            raise SystemExit(snapshot["error"])
        output = Path(args.output)
        output.write_text(json.dumps(snapshot["services"], ensure_ascii=False, indent=2) + "\n")
        print(f"{output}: {len(snapshot['services'])} Weboberflächen")
        return
    server = DashboardServer((args.host, args.port), discovery)
    discovery.schedule()
    LOG.info("Homelab: http://%s:%s · Suchnetz %s", args.host, args.port, discovery.network)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
