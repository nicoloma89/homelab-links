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

from auth import Auth, AuthError, reset as reset_login
from logbook import LIMIT as LOG_LIMIT, compare
from node64 import Node64Error
from settings import Settings
from switches import SwitchError, switch

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DEFAULT_PORTS = "80,443,81,3000,3080,3081,3082,4568,5000,5678,8000,8006,8007,8070,8080,8081,8082,8090,8123,8443,8888,8971,9000,9090,9443,18080"
UPTIME_DAYS = 14
FORGET_DAYS = 30  # Unreachable discoveries disappear from the history after this time.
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


def host_names(value):
    """Host names from ALLOWED_HOSTS, comma-separated and without port."""
    return {name.strip().rstrip(".").lower() for name in value.split(",") if name.strip()}


def host_allowed(header, names=()):
    """Accept only addresses that a foreign website cannot point at this server (DNS rebinding)."""
    try:
        host = (urlsplit("//" + (header or "")).hostname or "").rstrip(".")
    except ValueError:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    # Names without a dot only exist in the local network.
    return bool(host) and ("." not in host or host == "home.lab" or host in names)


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


def dns_servers(network, configured=""):
    servers = []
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


# Matched against the page title only, so a mere mention in another page never counts.
TITLE_FINGERPRINTS = [
    (r"proxmox backup server", "Proxmox Backup", "💾", "Infra", "Server", "Backup, Proxmox"),
    (r"grafana", "Grafana", "📊", "Infra", "Dienst", "Monitoring, Diagramme"),
    (r"prometheus", "Prometheus", "📊", "Infra", "Dienst", "Monitoring"),
    (r"metabase", "Metabase", "📊", "Anwendungen", "Dienst", "Auswertung, Datenbank"),
    (r"vaultwarden|bitwarden", "Vaultwarden", "🛡️", "Anwendungen", "Dienst", "Passwörter"),
    (r"coolify", "Coolify", "🐳", "Infra", "Server", "Docker, Deployment"),
    (r"baserow", "Baserow", "📄", "Anwendungen", "Dienst", "Datenbank, Tabellen"),
    (r"truenas", "TrueNAS", "🗄️", "Infra", "Server", "NAS, Speicher"),
    (r"reolink", "Reolink", "📹", "Kameras", "Kamera", "Kamera, Video"),
    (r"kostal|smart energy meter|^scb$", "", "⚡", "Smart Home", "Energie", "Energie, Strom"),
    (r"fritz!repeater", "FRITZ!Repeater", "📶", "Netzwerk", "Netzwerk", "WLAN, Repeater"),
]

FINGERPRINTS = [
    ("frigate", "Frigate", "📹", "Kameras", "Kamera", "Kamera, Video, NVR"),
    ("preismonitor", "Preismonitor", "📊", "Geschäftlich", "Projekt", "Preise, Monitoring"),
    ("esphome", "ESPHome", "🔌", "Smart Home", "ESP", "ESP, Sensor, Smart Home"),
    ("tasmota", "Tasmota", "🔌", "Smart Home", "ESP", "ESP, Sensor, Smart Home"),
    ("esp easy", "ESP Easy", "🔌", "Smart Home", "ESP", "ESP, Sensor"),
    ("espeasy", "ESP Easy", "🔌", "Smart Home", "ESP", "ESP, Sensor"),
    ("wled", "WLED", "💡", "Smart Home", "ESP", "ESP, Licht, LED"),
    ("shelly", "Shelly", "🔌", "Smart Home", "Smart Home", "Schalter, Energie"),
    ("home assistant", "Home Assistant", "🏠", "Smart Home", "Smart Home", "Automation, Sensoren"),
    ("pi-hole", "Pi-hole", "🛡️", "Netzwerk", "Netzwerk", "DNS, Werbeblocker"),
    ("portainer", "Portainer", "🐳", "Infra", "Server", "Docker, Container"),
    ("paperless", "Paperless", "📄", "Geschäftlich", "Dienst", "Dokumente, Archiv"),
    ("proxmox", "Proxmox", "🖥️", "Infra", "Server", "Virtualisierung, Backup"),
    ("nextcloud", "Nextcloud", "☁️", "Privat", "Dienst", "Cloud, Dateien"),
    ("open webui", "Open WebUI", "💬", "Infra", "Dienst", "KI, Chat, Modelle"),
    ("nginx proxy manager", "Nginx Proxy Manager", "🔀", "Netzwerk", "Netzwerk", "Proxy, Domains"),
    ("openmediavault", "OMV", "🗄️", "Infra", "Server", "NAS, Speicher"),
    ("fritz!box", "FRITZ!Box", "📶", "Netzwerk", "Netzwerk", "Router, WLAN"),
]


GENERIC_TITLE = re.compile(r"^(\d{3}\b|error|not found|bad request|site not available|welcome to nginx|index of|loading|login$|sign in$|apache2 .*default page)", re.I)
LOGIN_PART = re.compile(r"^(anmelden|anmeldung|einloggen|log ?in|sign in|welcome back|willkommen|main menu)$", re.I)


def clean_title(title):
    """Drop login wording such as "Anmelden - App" or "Welcome back | App"."""
    parts = re.split(r"(\s+[|·–—-]\s+)", title)
    names = [part for part in parts[::2] if part and not LOGIN_PART.match(part.strip())]
    return title if len(names) == len(parts[::2]) else " · ".join(names)


def identify(result, hostname, hints):
    result = dict(result)
    fingerprint = result.pop("fingerprint", "")
    hint = hints.get(endpoint_key(result["url"]), {})
    short_name = re.sub(r"\.(fritz\.box|local|lan)$", "", hostname, flags=re.I)
    title = clean_title(result["title"])
    generic_title = not title or GENERIC_TITLE.search(title)
    name = title if not generic_title else (f"{short_name} · {result['port']}" if short_name and result["port"] not in (80, 443) else short_name or "Weboberfläche")
    details = {"name": name, "emoji": "🌐", "group": "Sonstiges" if generic_title else "Anwendungen", "kind": "Weboberfläche", "tags": "", "description": title if not generic_title else ""}
    known = next((entry for entry in TITLE_FINGERPRINTS if re.search(entry[0], result["title"], re.I)), None)
    for token, label, emoji, group, kind, tags in () if known else FINGERPRINTS:
        if token in fingerprint:
            details.update(name=short_name if kind in ("ESP", "Kamera", "Smart Home") and short_name else label, emoji=emoji, group=group, kind=kind, tags=tags)
            break
    else:
        if known:
            details.update(name=known[1] or name, emoji=known[2], group=known[3], kind=known[4], tags=known[5])
        elif re.search(r"(^|[\s_-])(esp|espressif)", fingerprint + " " + hostname.lower()):
            details.update(name=short_name or name, emoji="🔌", group="Smart Home", kind="ESP", tags="ESP, Sensor")
        if hostname.lower().startswith("shelly"):
            details.update(name=short_name or name, emoji="🔌", group="Smart Home", kind="Smart Home", tags="Shelly, Schalter, Energie")
        if "cam" in hostname.lower():
            details.update(name=short_name or name, emoji="📹", group="Kameras", kind="Kamera", tags="Kamera, Video")
        if not known and re.search(r"zaehler|zähler|meross|smart-?(switch|plug)|sensor", hostname, re.I):
            details.update(name=short_name or name, emoji="🔌", group="Smart Home", kind="Smart Home", tags="Smart Home")
        if not known and re.match(r"(nas|truenas|omv)\d*($|[.-])", hostname, re.I):
            details.update(name=short_name or name, emoji="🗄️", group="Infra", kind="Server", tags="NAS, Speicher")
    # Several Proxmox nodes stay distinguishable: "pve2 - Proxmox ..." becomes "Proxmox pve2".
    node = re.match(r"([\w.-]+) - Proxmox ", result["title"])
    if node and node.group(1).lower() != "proxmox":
        details["name"] += " " + node.group(1)
    for key in ("name", "emoji", "group", "subgroup", "description", "tags"):
        if hint.get(key):
            details[key] = hint[key]
    if hint.get("name"):
        details["kind"] = "Dienst" if hint.get("group") in ("Privat", "Geschäftlich") else details["kind"]
    if hint.get("url"):
        details["url"] = hint["url"]
    return {**result, **details, "hostname": hostname, "id": f"{result['ip']}:{result['port']}", "online": True}


def count_day(days, day, online):
    """Reachability per day as [successful, all] scans, limited to the latest days."""
    result = {key: list(value) for key, value in (days or {}).items()}
    entry = result.setdefault(day, [0, 0])
    entry[0] += bool(online)
    entry[1] += 1
    return dict(sorted(result.items())[-UPTIME_DAYS:])


class Discovery:
    def __init__(self, network, ports, interval=300, state_path=None, hints_path=None, timeout=0.4, dns=""):
        self.network, self.ports = self.validated(network, ports)
        self.dns = dns
        self.generation = 0  # Rises with every change of the search settings.
        self.interval = max(60, interval)
        self.timeout = max(0.1, min(timeout, 3))
        self.state_path = Path(state_path) if state_path else None
        self.hints = {}
        self.lock = threading.Lock()
        self.status = {"network": str(self.network), "ports": self.ports, "interval": self.interval, "scanning": False, "startedAt": None, "lastScan": None, "nextScan": None, "checked": 0, "total": 0, "error": None, "lastEvent": None, "services": []}
        self.log = []  # Network logbook, oldest first. Served separately to keep polling small.
        if hints_path:
            try:
                for entry in json.loads(Path(hints_path).read_text()):
                    if isinstance(entry, dict) and entry.get("url"):
                        self.hints[endpoint_key(entry["url"])] = entry
            except FileNotFoundError:
                pass  # The start collection is optional.
            except (OSError, ValueError, TypeError):
                LOG.warning("Could not read the existing scan hints.")
        if self.state_path and self.state_path.exists():
            try:
                saved = json.loads(self.state_path.read_text())
                if saved.get("network") == str(self.network):
                    self.status.update(services=saved.get("services", []), lastScan=saved.get("lastScan"))
                    self.log = [entry for entry in saved.get("log", []) if isinstance(entry, dict)][-LOG_LIMIT:]
                    self.status["lastEvent"] = self.log[-1]["at"] if self.log else None
            except (OSError, ValueError, TypeError, AttributeError, KeyError):
                LOG.warning("Could not read the saved scan.")

    @staticmethod
    def validated(network, ports):
        network = validate_network(network)
        ports = sorted(set(int(p) for p in ports if str(p).strip()))
        if not ports or len(ports) > 64 or any(p < 1 or p > 65535 for p in ports):
            raise ValueError("Zwischen 1 und 64 gültige Ports angeben.")
        return network, ports

    def configure(self, network, ports, interval, dns):
        """Apply new settings while running. A search with the old ones is dropped and starts over."""
        network, ports = self.validated(network, ports)
        with self.lock:
            renew = (network, ports, dns) != (self.network, self.ports, self.dns)
            if network != self.network:
                # What is no longer searched must not appear as an outage.
                self.log = [entry for entry in self.log if entry.get("ip") and ipaddress.ip_address(entry["ip"]) in network]
                self.status["lastEvent"] = self.log[-1]["at"] if self.log else None
            self.status["services"] = [s for s in self.status["services"] if ipaddress.ip_address(s["ip"]) in network and s["port"] in ports]
            self.network, self.ports, self.interval, self.dns = network, ports, max(60, interval), dns
            self.status.update(network=str(network), ports=ports, interval=self.interval)
            if renew:
                self.generation += 1
                self.status["nextScan"] = None
            elif self.status["nextScan"]:
                self.status["nextScan"] = min(self.status["nextScan"], time.time() + self.interval)
        LOG.info("Scan settings: %s, %s ports, every %s seconds", network, len(ports), self.interval)

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.status)

    def start_scan(self):
        with self.lock:
            if self.status["scanning"]:
                return False
            self.status.update(scanning=True, startedAt=now(), checked=0, total=len(list(self.network.hosts())) * len(self.ports), error=None)
            job = (self.generation, self.network, self.ports, self.dns)
        threading.Thread(target=self._scan, args=job, daemon=True, name="discovery-scan").start()
        return True

    def _scan(self, generation, network, ports, dns):
        try:
            found = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=48) as pool:
                futures = [pool.submit(probe, str(ip), port, self.timeout, urlsplit(self.hints.get((str(ip), port), {}).get("url", "/")).path or "/") for ip in network.hosts() for port in ports]
                for future in concurrent.futures.as_completed(futures):
                    if generation != self.generation:
                        pool.shutdown(wait=False, cancel_futures=True)
                        return
                    result = future.result()
                    if result:
                        found.append(result)
                    with self.lock:
                        self.status["checked"] += 1
            addresses = {s["ip"] for s in found}
            servers = dns_servers(network, dns)
            with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
                names = dict(zip(addresses, pool.map(lambda ip: reverse_dns(ip, servers), addresses)))
            completed = now()
            old = {s["id"]: s for s in self.snapshot()["services"]}
            current = {}
            for result in found:
                service = identify(result, names.get(result["ip"], ""), self.hints)
                service.update(firstSeen=old.get(service["id"], {}).get("firstSeen", completed), lastSeen=completed, days=count_day(old.get(service["id"], {}).get("days"), completed[:10], True))
                current[service["id"]] = service
            # Retain missing devices so temporary outages don't erase a discovery.
            oldest = datetime.fromtimestamp(time.time() - FORGET_DAYS * 86400, timezone.utc).isoformat(timespec="seconds")
            for identity, service in old.items():
                if identity not in current and service.get("lastSeen", completed) >= oldest:
                    current[identity] = {**service, "online": False, "days": count_day(service.get("days"), completed[:10], False)}
            events = compare(old, current, completed)
            services = sorted(current.values(), key=lambda s: (int(ipaddress.ip_address(s["ip"])), s["port"]))
            with self.lock:
                if generation != self.generation:
                    return
                self.log = [*self.log, *events][-LOG_LIMIT:]
                self.status.update(services=services, lastScan=completed, nextScan=time.time() + self.interval, lastEvent=completed if events else self.status["lastEvent"])
            if self.state_path:
                self.state_path.parent.mkdir(parents=True, exist_ok=True)
                temporary = self.state_path.with_suffix(".tmp")
                temporary.write_text(json.dumps({**self.snapshot(), "log": self.log}, ensure_ascii=False, indent=2) + "\n")
                temporary.replace(self.state_path)
            LOG.info("Scan finished: %s web interfaces on %s devices", len(found), len(addresses))
        except Exception:
            LOG.exception("Network scan failed")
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


class Collection:
    """The shared link collection. Clients send individual changes, never the whole list."""
    LIMITS = {"name": 80, "group": 40, "subgroup": 60, "emoji": 16, "description": 180, "tags": 180}
    HALF_LIFE = 30 * 24 * 60 * 60 * 1000  # A click counts half after 30 days.
    MAX_LINKS = 2000
    BACKUPS = 14

    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.data = self._load()

    @staticmethod
    def _empty():
        return {"epoch": secrets.token_hex(8), "version": 0, "initialized": False, "links": [], "ignored": [], "usage": {}}

    def _backups(self):
        return sorted(self.path.parent.glob(self.path.stem + "-????-??-??.json"), reverse=True)

    def _load(self):
        if not self.path.exists() and not self._backups():
            return self._empty()
        for candidate in [self.path, *self._backups()]:
            try:
                data = json.loads(candidate.read_text())
                loaded = {**self._empty(), "version": int(data["version"]), "initialized": data.get("initialized", True) is True, "links": [self.link(item) for item in data["links"]], "ignored": [str(x) for x in data["ignored"]], "usage": self.usage(data["usage"])}
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                LOG.warning("Could not read collection %s.", candidate.name)
                continue
            if candidate != self.path:
                LOG.warning("Collection restored from backup %s.", candidate.name)
                if self.path.exists():
                    self.path.replace(self.path.with_suffix(".defekt"))
            return loaded
        # Never start empty over unreadable data; that would overwrite it.
        raise SystemExit(f"The collection {self.path} and its backups are not readable.")

    @staticmethod
    def web_url(value):
        value = str(value)
        parsed = urlsplit(value)
        if len(value) > 2000 or parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Nur HTTP- und HTTPS-Adressen ohne Zugangsdaten sind erlaubt.")
        return value

    @classmethod
    def link(cls, item):
        if not isinstance(item, dict):
            raise ValueError("Ungültiger Diensteintrag.")
        link = {key: str(item.get(key) or "")[:limit] for key, limit in cls.LIMITS.items()}
        link.update(id=str(item.get("id") or ""), url=cls.web_url(item.get("url")), favorite=item.get("favorite") is True, alias=cls.web_url(item["alias"]) if item.get("alias") else "", output=cls.output(item.get("output")))
        if not link["name"] or not 0 < len(link["id"]) <= 80:
            raise ValueError("Jeder Dienst braucht einen Namen und eine Kennung.")
        return link

    @staticmethod
    def output(value):
        """Number of the output that the search line may switch, 0 if switching is not allowed."""
        return value if type(value) is int and 1 <= value <= 8 else 0

    @classmethod
    def usage(cls, values):
        result = {}
        for url, entry in values.items():
            score, last = float(entry["score"]), int(entry["last"])
            if 0 <= score < 1e6 and 0 <= last < 1e14:
                result[cls.web_url(url)] = {"score": score, "last": last}
        return result

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.data)

    @property
    def version(self):
        with self.lock:
            return f"{self.data['epoch']}:{self.data['version']}"

    def _count(self, usage, url, score, last):
        """Add clicks to a score that fades over time."""
        old = usage.get(url, {"score": 0, "last": last})
        newest = max(old["last"], last)
        fade = lambda entry_score, entry_last: entry_score * 2 ** (-(newest - entry_last) / self.HALF_LIFE)
        usage[url] = {"score": fade(old["score"], old["last"]) + fade(score, last), "last": newest}

    def apply(self, change):
        if not isinstance(change, dict):
            raise ValueError("Ungültige Änderung.")
        with self.lock:
            data = copy.deepcopy(self.data)
            removed = {str(x) for x in change.get("remove", [])}
            links = {item["id"]: item for item in data["links"] if item["id"] not in removed}
            for item in change.get("upsert", []):
                link = self.link(item)
                for key in ("alias", "output"):  # A page from before these fields existed.
                    if key not in item and link["id"] in links:
                        link[key] = links[link["id"]][key]
                links[link["id"]] = link
            if len(links) > self.MAX_LINKS:
                raise ValueError(f"Höchstens {self.MAX_LINKS} Dienste sind möglich.")
            shown = {str(x) for x in change.get("unignore", [])}
            ignored = [x for x in data["ignored"] if x not in shown]
            ignored += [x for x in (str(x)[:300] for x in change.get("ignore", [])) if x not in ignored]
            usage = {} if change.get("resetUsage") is True else data["usage"]
            stamp = int(time.time() * 1000)
            for url, entry in self.usage(change.get("usage", {})).items():
                self._count(usage, url, entry["score"], min(entry["last"], stamp))
            if change.get("open"):
                self._count(usage, self.web_url(change["open"]), 1, stamp)
            usage = {url: entry for url, entry in usage.items() if entry["score"] * 2 ** (-(stamp - entry["last"]) / self.HALF_LIFE) > .05}
            data.update(links=list(links.values()), ignored=ignored[-5000:], usage=usage, initialized=data["initialized"] or set(change) != {"open"}, version=data["version"] + 1)
            self._store(data)
            self.data = data
            return copy.deepcopy(data)

    def set_alias(self, identity, alias):
        link = next((item for item in self.snapshot()["links"] if item["id"] == identity), None)
        return self.apply({"upsert": [{**link, "alias": alias}]}) if link else self.snapshot()

    def _store(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Keep the state from before the first change of each day.
        backup = self.path.with_name(f"{self.path.stem}-{datetime.now(timezone.utc):%Y-%m-%d}.json")
        if self.path.exists() and not backup.exists():
            copying = backup.with_suffix(".tmp")
            copying.write_bytes(self.path.read_bytes())
            copying.replace(backup)
            for old in self._backups()[self.BACKUPS:]:
                old.unlink()
        temporary = self.path.with_suffix(".tmp")
        with temporary.open("w") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(self.path)


class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, discovery, collection=None, auth=None, node64=None, hosts=(), settings=None):
        super().__init__(address, DashboardHandler)
        self.hosts = hosts
        self.discovery = discovery
        self.collection = collection
        self.auth = auth
        self.node64 = node64
        self.settings = settings


class DashboardHandler(BaseHTTPRequestHandler):
    def reply(self, status, content, content_type="application/json; charset=utf-8", cookie=None):
        data = content.encode("utf-8") if isinstance(content, str) else content
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Homelab-Dashboard", "1")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def known_host(self):
        """Reply with 403 and return False when the page was opened under an unknown name."""
        if host_allowed(self.headers.get("Host"), self.server.hosts):
            return True
        self.reply(403, json.dumps({"error": "Dieser Name ist nicht freigegeben. Trage ihn auf dem Server in .env unter ALLOWED_HOSTS ein."}, ensure_ascii=False))
        return False

    def permitted(self):
        """Reply with 401 and return False while the dashboard is locked for this browser."""
        if self.server.auth is None:
            return True
        try:
            if self.server.auth.allowed(self.headers):
                return True
        except AuthError as error:
            self.reply(error.status, json.dumps({"error": str(error)}, ensure_ascii=False))
            return False
        self.reply(401, '{"error":"Bitte anmelden.","locked":true}')
        return False

    def read_body(self, limit):
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = -1
        return self.rfile.read(length) if 0 <= length <= limit else None

    def do_GET(self):
        path = urlsplit(self.path).path
        if not self.known_host():
            return
        if path == "/api/health":
            self.reply(200, '{"ok":true}')
        elif path == "/api/auth" and self.server.auth:
            try:
                self.reply(200, json.dumps(self.server.auth.status(self.headers), ensure_ascii=False))
            except AuthError as error:
                self.reply(error.status, json.dumps({"error": str(error)}, ensure_ascii=False))
        elif (path.startswith("/api/") or path == "/discovered.json") and not self.permitted():
            return
        elif path == "/api/config":
            try:
                defaults = json.loads(hints_file().read_text())
                if not isinstance(defaults, list):
                    defaults = []
            except (OSError, ValueError):
                defaults = []
            self.reply(200, json.dumps({"defaultLinks": defaults, "intranetDomain": self.server.node64.domain if self.server.node64 else None}, ensure_ascii=False))
        elif path == "/api/discovery":
            collection = self.server.collection
            self.reply(200, json.dumps({**self.server.discovery.snapshot(), "collectionVersion": collection.version if collection else None}, ensure_ascii=False))
        elif path == "/api/settings" and self.server.settings:
            self.reply(200, json.dumps(self.server.settings.public(), ensure_ascii=False))
        elif path == "/api/log":
            self.reply(200, json.dumps(self.server.discovery.log, ensure_ascii=False))
        elif path == "/api/collection" and self.server.collection:
            self.reply(200, json.dumps(self.server.collection.snapshot(), ensure_ascii=False))
        else:
            language = re.fullmatch(r"/languages/([A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})?\.json)", path)
            files = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/i18n.js": ("i18n.js", "text/javascript"), "/languages/list.js": ("languages/list.js", "text/javascript"), "/styles.css": ("styles.css", "text/css"), "/discovered.json": ("discovered.json", "application/json"), "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"), "/manifest.en.webmanifest": ("manifest.en.webmanifest", "application/manifest+json"), "/sw.js": ("sw.js", "text/javascript"), "/pwa.js": ("pwa.js", "text/javascript"), "/settings.js": ("settings.js", "text/javascript"), "/icons/app-192.png": ("icons/app-192.png", "image/png"), "/icons/app-512.png": ("icons/app-512.png", "image/png"), "/icons/app.svg": ("icons/app.svg", "image/svg+xml")}
            if language:
                files[path] = ("languages/" + language[1], "application/json")
            if path not in files:
                self.reply(404, '{"error":"Nicht gefunden"}')
                return
            filename, content_type = files[path]
            try:
                self.reply(200, (hints_file() if path == "/discovered.json" else WEB / filename).read_bytes(), (content_type if content_type == "image/png" else content_type + "; charset=utf-8"))
            except OSError:
                self.reply(404, '{"error":"Datei nicht gefunden"}')

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        path = urlsplit(self.path).path
        if not self.known_host():
            return
        action = path.removeprefix("/api/auth/") if path.startswith("/api/auth/") and self.server.auth else None
        if path != "/api/scan" and action not in Auth.ACTIONS and not (path == "/api/collection" and self.server.collection) and not (path == "/api/switch" and self.server.collection and self.server.auth) and not (path == "/api/intranet" and self.server.collection and self.server.node64) and not (path == "/api/settings" and self.server.settings):
            self.reply(404, '{"error":"Nicht gefunden"}')
            return
        # Same-origin browser requests only; prevents third-party sites from triggering scans or edits.
        origin = self.headers.get("Origin")
        if self.headers.get("X-Homelab-Request") != "1" or (origin and urlsplit(origin).netloc != self.headers.get("Host")):
            self.reply(403, '{"error":"Anfrage nicht erlaubt"}')
            return
        if action:
            self.handle_login(action)
            return
        if not self.permitted():
            return
        if path == "/api/collection":
            self.change_collection()
            return
        if path == "/api/intranet":
            self.change_intranet_name()
            return
        if path == "/api/switch":
            self.change_switch()
            return
        if path == "/api/settings":
            self.change_settings()
            return
        started = self.server.discovery.start_scan()
        self.reply(202 if started else 200, json.dumps({"started": started, **self.server.discovery.snapshot()}))

    def handle_login(self, action):
        raw = self.read_body(64 * 1024)
        try:
            body = json.loads(raw or b"")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            self.reply(400, '{"error":"Ungültige Anfrage."}')
            return
        try:
            result, cookie = self.server.auth.handle(action, body, self.headers, self.headers.get("X-Real-IP") or self.client_address[0])
        except AuthError as error:
            self.reply(error.status, json.dumps({"error": str(error)}, ensure_ascii=False))
        except OSError:
            LOG.exception("Could not save the login data")
            self.reply(500, '{"error":"Der Server konnte die Änderung nicht speichern."}')
        else:
            self.reply(200, json.dumps(result, ensure_ascii=False), cookie=cookie)

    def change_collection(self):
        raw = self.read_body(3 * 1024 * 1024)
        if raw is None:
            self.reply(413, '{"error":"Die Änderung ist zu groß."}')
            return
        try:
            result = self.server.collection.apply(json.loads(raw))
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            message = str(error) if type(error) is ValueError else "Ungültige Änderung."
            self.reply(400, json.dumps({"error": message}, ensure_ascii=False))
        except OSError:
            LOG.exception("Could not save the collection")
            self.reply(500, '{"error":"Der Server konnte die Änderung nicht speichern."}')
        else:
            self.reply(200, json.dumps(result, ensure_ascii=False))

    def change_intranet_name(self):
        """Body: {"id": ..., "name": "frigate"}; an empty name removes the intranet link."""
        store, node64 = self.server.collection, self.server.node64
        try:
            body = json.loads(self.read_body(4096) or b"")
            identity, name = str(body["id"]), str(body["name"]).strip()
        except (ValueError, TypeError, KeyError):
            self.reply(400, '{"error":"Ungültige Anfrage."}')
            return
        link = next((item for item in store.snapshot()["links"] if item["id"] == identity), None)
        if not link:
            self.reply(404, '{"error":"Diesen Dienst gibt es nicht mehr."}')
            return
        try:
            current = urlsplit(link["alias"]).hostname
            if not name or node64.full_name(name) == current:
                node64.remove(link)
                store.set_alias(identity, "")
            if name:
                store.set_alias(identity, node64.create(link, name))
                if current and node64.full_name(name) != current:
                    node64.remove(link)
            self.reply(200, json.dumps(store.snapshot(), ensure_ascii=False))
        except Node64Error as error:
            self.reply(error.status, json.dumps({"error": str(error)}, ensure_ascii=False))
        except (OSError, ValueError):
            LOG.exception("Could not save the intranet link")
            self.reply(500, '{"error":"Der Server konnte die Änderung nicht speichern."}')

    def change_switch(self):
        """Body: {"id": ..., "on": true}. Without a login anyone in the LAN could switch."""
        try:
            body = json.loads(self.read_body(4096) or b"")
            identity, on = str(body["id"]), body["on"]
            if not isinstance(on, bool):
                raise ValueError
        except (ValueError, TypeError, KeyError):
            self.reply(400, '{"error":"Ungültige Anfrage."}')
            return
        link = next((item for item in self.server.collection.snapshot()["links"] if item["id"] == identity), None)
        try:
            if not self.server.auth.enabled:
                raise SwitchError("Zum Schalten muss der Login eingeschaltet sein.", 403)
            if not link or not link["output"]:
                raise SwitchError("Dieses Gerät ist nicht zum Schalten freigegeben.", 403)
            before = switch(link["url"], link["output"] - 1, on, self.server.discovery.network)
            self.reply(200, json.dumps({"before": before, "on": on}))
        except (SwitchError, AuthError) as error:
            self.reply(error.status, json.dumps({"error": str(error)}, ensure_ascii=False))

    def change_settings(self):
        """Answers with the new settings; see Settings.change for the body."""
        try:
            body = json.loads(self.read_body(16 * 1024) or b"")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            self.reply(400, '{"error":"Ungültige Anfrage."}')
            return
        try:
            if self.server.auth:
                self.server.auth.require_proof(self.headers)
            self.server.settings.change(body, self.server)
            self.reply(200, json.dumps(self.server.settings.public(), ensure_ascii=False))
        except (AuthError, Node64Error) as error:
            self.reply(error.status, json.dumps({"error": str(error)}, ensure_ascii=False))
        except ValueError as error:
            self.reply(400, json.dumps({"error": str(error)}, ensure_ascii=False))
        except OSError:
            LOG.exception("Could not save the settings")
            self.reply(500, '{"error":"Der Server konnte die Änderung nicht speichern."}')

    def log_message(self, fmt, *args):
        if self.path not in ("/api/health", "/api/discovery", "/api/collection", "/api/auth", "/api/log"):
            LOG.info("%s %s", self.client_address[0], fmt % args)


def hints_file():
    """Optional start collection; in Docker it lives in the data volume."""
    return Path(os.environ.get("DISCOVERED_FILE") or ROOT / "discovered.json")


def load_local_environment():
    """Use checkout-local settings without executing shell code or overriding env."""
    try:
        lines = (ROOT / ".env").read_text().splitlines()
    except OSError:
        return
    for line in lines:
        key, separator, value = line.strip().partition("=")
        if separator and (key.startswith(("DISCOVERY_", "NODE64_")) or key in ("PORT", "BIND_HOST", "ALLOWED_HOSTS")):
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
    parser.add_argument("--once", action="store_true", help="scan once and write the list of services as JSON")
    parser.add_argument("--reset-login", action="store_true", help="delete passkeys and password and turn the login off")
    parser.add_argument("--output", default=str(hints_file()))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    login_file = Path(args.state).with_name("login.json")
    if args.reset_login:
        print("Login turned off, passkeys and password deleted." if reset_login(login_file) else "No login was set up.")
        return
    dns = os.environ.get("DISCOVERY_DNS", "")
    search = {"network": args.network, "ports": args.ports, "interval": args.interval, "dns": dns}
    node64 = {key: os.environ.get(name, "").strip() for key, name in (("url", "NODE64_URL"), ("key", "NODE64_API_KEY"), ("domain", "NODE64_DOMAIN"), ("fingerprint", "NODE64_FINGERPRINT"))}
    settings = Settings(Path(args.state).with_name("settings.json"), search, node64)
    # A single run with --once follows its own arguments.
    values = search if args.once else settings.values("search")
    try:
        discovery = Discovery(values["network"], values["ports"].split(","), values["interval"], None if args.once else args.state, hints_file(), args.timeout, values["dns"])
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
        print(f"{output}: {len(snapshot['services'])} web interfaces")
        return
    server = DashboardServer((args.host, args.port), discovery, Collection(Path(args.state).with_name("collection.json")), Auth(login_file), settings.node64(), host_names(os.environ.get("ALLOWED_HOSTS", "")), settings)
    discovery.schedule()
    LOG.info("Homelab: http://%s:%s · scanning %s", args.host, args.port, discovery.network)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
