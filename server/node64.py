"""Readable intranet names (frigate.lab) through a Node64 gateway. Standard library only.

A name consists of two entries on the gateway: a DNS64 record pointing at the gateway and a
PROXY64 host forwarding to the service. Services that use HTTPS keep it: their name also gets a
self-signed certificate, unless the gateway has a matching one. Only entries created here are ever deleted.
"""
import hashlib
import hmac
import http.client
import ipaddress
import json
import logging
from pathlib import Path
import re
import socket
import ssl
import threading
from urllib.parse import urlsplit

LOG = logging.getLogger("homelab.node64")
PRIVATE_RANGES = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
LABEL = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")


class Node64Error(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def is_private(address):
    return address.version == 4 and any(address in network for network in PRIVATE_RANGES)


class Node64:
    TIMEOUT = 4
    AUTO_CERTIFICATE, HTTP_ONLY = 0, -1  # Values of cert_id besides a certificate's own id.
    CERTIFICATE_DAYS = 800  # Apple devices refuse more than 825.

    def __init__(self, url, api_key, domain="lab", fingerprint="", pin_path=None):
        parsed = urlsplit(url.strip())
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.path.rstrip("/") not in ("", "/api") or parsed.query or parsed.fragment:
            raise ValueError("NODE64_URL muss eine HTTPS-Adresse sein, z. B. https://192.168.1.2:8080")
        self.host, self.port = parsed.hostname, parsed.port or 443
        self.api_key = api_key.strip()
        if not self.api_key.startswith("node64_") or not self.api_key.isascii() or not self.api_key.isprintable() or " " in self.api_key:
            raise ValueError("NODE64_API_KEY muss ein API-Key der Node sein (node64_…).")
        self.domain = domain.strip().strip(".").lower()
        if not self.domain or not all(LABEL.fullmatch(part) for part in self.domain.split(".")):
            raise ValueError("NODE64_DOMAIN ist keine gültige Domain, z. B. lab")
        self.fingerprint = fingerprint.replace(":", "").strip().lower()
        if self.fingerprint and not re.fullmatch(r"[0-9a-f]{64}", self.fingerprint):
            raise ValueError("NODE64_FINGERPRINT muss ein SHA-256-Fingerabdruck sein.")
        self.pin_path = Path(pin_path) if pin_path else None
        self.lock = threading.Lock()

    # ---- connection
    def _check_certificate(self, certificate):
        """Gateways use self-signed certificates, so the first one seen is remembered."""
        actual = hashlib.sha256(certificate).hexdigest()
        expected, name = self.fingerprint, f"{self.host}:{self.port}"
        if not expected and self.pin_path and self.pin_path.exists():
            try:
                saved = json.loads(self.pin_path.read_text())
                expected = saved["sha256"] if saved["host"] == name else ""
            except (OSError, ValueError, KeyError, TypeError):
                raise Node64Error("Der gemerkte Node64-Fingerabdruck ist nicht lesbar.") from None
        if expected:
            if not hmac.compare_digest(actual, expected):
                raise Node64Error("Das Zertifikat von Node64 hat sich geändert. Der API-Key wurde nicht gesendet.")
        elif self.pin_path:
            self.pin_path.parent.mkdir(parents=True, exist_ok=True)
            self.pin_path.write_text(json.dumps({"host": name, "sha256": actual}) + "\n")
            LOG.info("Node64 certificate remembered: %s", actual)

    def request(self, method, path, body=None):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE  # The exact certificate is checked below instead.
        connection = http.client.HTTPSConnection(self.host, self.port, timeout=self.TIMEOUT, context=context)
        try:
            connection.connect()
            self._check_certificate(connection.sock.getpeercert(binary_form=True))
            headers = {"Authorization": "Bearer " + self.api_key}
            if body is not None:
                headers["Content-Type"] = "application/json"
            connection.request(method, "/api" + path, None if body is None else json.dumps(body), headers)
            response = connection.getresponse()
            data = response.read(8 * 1024 * 1024)
            status = response.status
        except (OSError, http.client.HTTPException) as error:
            LOG.warning("Node64 %s %s: %s", method, path, error)
            raise Node64Error("Node64 ist nicht erreichbar.") from None
        finally:
            connection.close()
        try:
            result = json.loads(data) if data.strip() else None
        except ValueError:
            result = None
        if status in (401, 403):
            raise Node64Error("Node64 lehnt den API-Key ab oder er darf nur lesen.")
        if not 200 <= status < 300:
            detail = result.get("error") if isinstance(result, dict) else None
            raise Node64Error(f"Node64 meldet: {str(detail or status)[:200]}")
        return result

    def _list(self, path):
        result = self.request("GET", path)
        if result is None:
            return []
        if not isinstance(result, list):
            raise Node64Error("Node64 antwortet unerwartet.")
        return result

    # ---- names
    def full_name(self, label):
        label = str(label).strip().lower()
        if label.endswith("." + self.domain):
            label = label[:-len(self.domain) - 1]
        if not LABEL.fullmatch(label):
            raise Node64Error("Der Name darf nur aus a–z, 0–9 und Bindestrichen bestehen.", 400)
        return f"{label}.{self.domain}"

    def _gateway_ip(self):
        try:
            return socket.gethostbyname(self.host)
        except OSError:
            raise Node64Error("Die Adresse von Node64 lässt sich nicht auflösen.") from None

    def _lan_access_list(self, target):
        """The gateway may also serve public sites, so a name is only created behind a LAN-only list."""
        for entry in self._list("/cdn64/access-lists"):
            access = entry.get("access_list", entry)
            rules = access.get("rules") or []
            if access.get("satisfy_any") or not rules or rules[-1] != {"action": "deny", "cidr": "all"}:
                continue
            try:
                allowed = [ipaddress.ip_network(rule["cidr"], strict=False) for rule in rules if rule["action"] == "allow"]
            except (ValueError, KeyError):
                continue
            if all(is_private(network.network_address) and is_private(network.broadcast_address) for network in allowed) and any(target in network for network in allowed if network.version == 4):
                return access["id"]
        raise Node64Error("In PROXY64 fehlt eine Zugriffsliste, die nur dein LAN erlaubt (LAN erlauben, danach alles verbieten).", 409)

    @staticmethod
    def _reachable(gateway, port):
        try:
            socket.create_connection((gateway, port), timeout=2).close()
            return True
        except OSError:
            return False

    def _https_port(self, gateway):
        """The port to open and whether the gateway's own redirect from HTTP leads there."""
        edge = self.request("GET", "/edge")
        config = edge.get("config") if isinstance(edge, dict) else None
        config = config if isinstance(config, dict) else {}
        announced = config.get("public_port") or config.get("https_port") or 443
        for port in dict.fromkeys((announced, 443)):
            if self._reachable(gateway, port):
                return port, port == announced
        raise Node64Error("Dieser Dienst braucht HTTPS, aber Port 443 von Node64 ist im Heimnetz nicht erreichbar. Bitte dort freigeben.", 409)

    @staticmethod
    def _https_address(name, port, path):
        return f"https://{name}{'' if port == 443 else f':{port}'}{path}"

    def _has_certificate(self, name):
        wanted = {name, "*." + name.partition(".")[2]}
        return any(entry.get("status") == "valid" and wanted & set(entry.get("names") or []) for entry in self._list("/certs"))

    def _delete_certificate(self, identity, name):
        """Only the self-signed certificate made for exactly this name; the host still using it goes next."""
        if any(entry.get("id") == identity and entry.get("source") == "self" and entry.get("names") == [name] for entry in self._list("/certs")):
            self.request("DELETE", f"/certs/{int(identity)}?force=1")

    @staticmethod
    def _marker(link_id):
        return "home.lab:" + hashlib.sha256(link_id.encode()).hexdigest()[:16]

    def _created(self, path, body):
        entry = self.request("POST", path, body)
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), int):
            raise Node64Error("Node64 antwortet unerwartet.")
        return entry["id"]

    def create(self, link, label):
        """Returns the address to open. Existing matching entries are used as they are."""
        with self.lock:
            name = self.full_name(label)
            url = urlsplit(link["url"])
            try:
                target = ipaddress.ip_address(url.hostname or "")
            except ValueError:
                target = None
            if target is None or not is_private(target):
                raise Node64Error("Das geht nur für Dienste mit einer IP-Adresse aus deinem LAN.", 400)
            gateway = self._gateway_ip()
            if str(target) == gateway:
                raise Node64Error("Für Node64 selbst lässt sich kein Name anlegen.", 400)
            port = url.port or (443 if url.scheme == "https" else 80)
            secure = url.scheme == "https"
            path = (url.path or "/") + (f"?{url.query}" if url.query else "") + (f"#{url.fragment}" if url.fragment else "")
            address = f"http://{name}{path}"
            hosts = [host for host in self._list("/cdn64/hosts") if name in (host.get("names") or [])]
            records = [record for record in self._list("/dns64/records") if record.get("name") == name]
            if hosts or records:
                same = [host for host in hosts if host.get("kind") == "proxy" and host.get("enabled") and (host.get("scheme"), host.get("target_host"), host.get("target_port")) == (url.scheme, str(target), port)]
                if same and any(record.get("type") == "A" and record.get("value") == gateway and record.get("enabled") for record in records):
                    if secure and same[0].get("cert_id") != self.HTTP_ONLY:
                        return self._https_address(name, self._https_port(gateway)[0], path)
                    return address
                raise Node64Error(f"{name} ist in Node64 schon vergeben.", 409)
            access = self._lan_access_list(target)
            certificate, redirect = self.HTTP_ONLY, False
            if secure:
                https_port, redirect = self._https_port(gateway)
                certificate, address = self.AUTO_CERTIFICATE, self._https_address(name, https_port, path)
            created = []  # Undone in reverse order when a later step fails.
            try:
                if secure and not self._has_certificate(name):
                    certificate = self._created("/certs", {"names": [name], "source": "self", "days": self.CERTIFICATE_DAYS})
                    created.append(f"/certs/{certificate}")
                created.append("/cdn64/hosts/%d" % self._created("/cdn64/hosts", {
                    "kind": "proxy", "names": [name], "enabled": True, "scheme": url.scheme, "target_host": str(target), "target_port": port,
                    "websockets": True, "http2": True, "http3": False, "cert_id": certificate, "force_ssl": redirect, "access_list_id": access}))
                self.request("POST", "/dns64/records", {"name": name, "type": "A", "value": gateway, "ttl": 300, "no_ptr": True, "comment": self._marker(link["id"])})
            except Node64Error:
                for entry in reversed(created):
                    try:
                        self.request("DELETE", entry)
                    except Node64Error:
                        LOG.error("%s (%s) was left behind in Node64", entry, name)
                raise
            LOG.info("Intranet link created: %s → %s:%s", name, target, port)
            return address

    def remove(self, link):
        """Delete the entries behind link["alias"], but only when they were created for this link."""
        with self.lock:
            name = (urlsplit(link.get("alias") or "").hostname or "").lower()
            if not name.endswith("." + self.domain):
                return False
            own = [record for record in self._list("/dns64/records") if record.get("name") == name and record.get("comment") == self._marker(link["id"])]
            if not own:
                return False
            # The marked record goes last: if anything fails before, a retry still recognises the entries.
            for host in self._list("/cdn64/hosts"):
                if host.get("names") == [name]:
                    if (host.get("cert_id") or 0) > 0:
                        self._delete_certificate(host["cert_id"], name)
                    self.request("DELETE", f"/cdn64/hosts/{int(host['id'])}")
            for record in own:
                self.request("DELETE", f"/dns64/records/{int(record['id'])}")
            LOG.info("Intranet link removed: %s", name)
            return True
