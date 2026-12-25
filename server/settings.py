"""Settings that can be changed in the dashboard. They take precedence over the environment."""
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import shutil
import threading

from node64 import Node64

LOG = logging.getLogger("homelab.settings")
SEARCH = ("network", "ports", "interval", "dns")
NODE64 = ("url", "key", "domain", "fingerprint")
MAX_DNS = 3
INTERVAL = (60, 24 * 60 * 60)


def _parts(value):
    return [part for part in re.split(r"[\s,;]+", str(value)) if part]


def clean_search(values):
    """Checked values in their stored form. Raises ValueError with a message for the user."""
    try:
        network = str(ipaddress.ip_network(str(values["network"]).strip(), strict=False))
    except ValueError:
        raise ValueError("Bitte das Suchnetz so angeben: 192.168.1.0/24") from None
    ports = _parts(values["ports"])
    if not all(re.fullmatch(r"[0-9]{1,5}", port) for port in ports):
        raise ValueError("Bitte die Ports als Zahlen angeben, mit Komma getrennt.")
    try:
        interval = int(values["interval"])
    except (ValueError, TypeError, OverflowError):
        interval = 0
    if not INTERVAL[0] <= interval <= INTERVAL[1]:
        raise ValueError("Der Abstand muss zwischen 1 Minute und 24 Stunden liegen.")
    servers = list(dict.fromkeys(_parts(values["dns"])))
    try:
        servers = [str(ipaddress.IPv4Address(server)) for server in servers]
    except ValueError:
        raise ValueError("Bitte die DNS-Server als IP-Adressen angeben, mit Komma getrennt.") from None
    if len(servers) > MAX_DNS:
        raise ValueError(f"Höchstens {MAX_DNS} DNS-Server sind möglich.")
    return {"network": network, "ports": ",".join(ports), "interval": interval, "dns": ",".join(servers)}


class Settings:
    def __init__(self, path, search, node64):
        """`search` and `node64` hold the values from the environment."""
        self.path = Path(path)
        self.pin_path = self.path.with_name("node64-certificate.json")
        self.defaults = {"search": search, "node64": node64}
        self.lock = threading.Lock()
        self.saved = self._load()

    def _load(self):
        empty = {"search": {}, "node64": {}}
        try:
            data = json.loads(self.path.read_text())
            return {group: {key: data[group][key] for key in keys if key in data[group]} for group, keys in (("search", SEARCH), ("node64", NODE64))}
        except FileNotFoundError:
            return empty
        except (OSError, ValueError, KeyError, TypeError):
            LOG.error("Die Einstellungen %s sind nicht lesbar. Es gelten die Werte aus der Umgebung.", self.path)
            return empty

    def _store(self, group, values):
        saved = {**self.saved, group: values}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        # Holds the API key, so only the service itself may read it.
        with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as handle:
            json.dump(saved, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(self.path)
        self.saved = saved

    def values(self, group):
        # The Node64 values belong together: a key must never meet the address of another source.
        if group == "node64":
            return self.saved["node64"] or self.defaults["node64"]
        return {**self.defaults["search"], **self.saved["search"]}

    def public(self):
        """Everything the page may know. The API key stays on the server."""
        with self.lock:
            node64 = dict(self.values("node64"))
            node64["hasKey"] = bool(node64.pop("key"))
            return {"search": self.values("search"), "node64": node64, "changed": {group: bool(values) for group, values in self.saved.items()}}

    def node64(self):
        """None when not configured. A typo switches off this feature, never the dashboard."""
        values = self.values("node64")
        if not values["url"] and not values["key"]:
            return None
        try:
            return Node64(values["url"], values["key"], values["domain"] or "lab", values["fingerprint"], self.pin_path)
        except ValueError as error:
            LOG.error("Node64 ist nicht aktiv: %s", error)
            return None

    # ---- changes from the page
    def change(self, body, server):
        """Body: {"search": {...}}, {"node64": {...}} or {"reset": "search" | "node64"}."""
        with self.lock:
            if body.get("reset") == "search":
                self._change_search(self.defaults["search"], server, reset=True)
            elif body.get("reset") == "node64":
                self._store("node64", {})
                server.node64 = self.node64()
            elif isinstance(body.get("search"), dict):
                self._change_search(clean_search({**self.values("search"), **body["search"]}), server)
            elif isinstance(body.get("node64"), dict):
                self._change_node64({key: str(body["node64"].get(key) or "").strip() for key in NODE64}, server)
            else:
                raise ValueError("Ungültige Anfrage.")

    def _change_search(self, values, server, reset=False):
        server.discovery.validated(values["network"], values["ports"].split(","))
        # Only differences are stored, so untouched values keep following the environment.
        self._store("search", {} if reset else {key: value for key, value in values.items() if value != self.defaults["search"][key]})
        server.discovery.configure(values["network"], values["ports"].split(","), values["interval"], values["dns"])

    def _change_node64(self, values, server):
        if not values["url"]:
            self._store("node64", {key: "" for key in NODE64})
            server.node64 = None
            return
        if not values["key"]:
            values["key"] = self._known_key(values)
        trial = self.pin_path.with_suffix(".trial")
        try:
            # Remember a new certificate only after the connection has worked.
            trial.unlink(missing_ok=True)
            if self.pin_path.exists():
                shutil.copyfile(self.pin_path, trial)
            gateway = Node64(values["url"], values["key"], values["domain"] or "lab", values["fingerprint"], trial)
            gateway.request("GET", "/dns64/records")
            self._store("node64", {**values, "domain": gateway.domain, "fingerprint": gateway.fingerprint})
            if trial.exists():
                trial.replace(self.pin_path)
            gateway.pin_path = self.pin_path
            server.node64 = gateway
        finally:
            trial.unlink(missing_ok=True)

    def _known_key(self, values):
        """The stored key may only go to the gateway it was entered for."""
        old = self.values("node64")
        try:
            before = Node64(old["url"], old["key"], "lab", old["fingerprint"])
            after = Node64(values["url"], old["key"], "lab", values["fingerprint"])
        except ValueError:
            same = False
        else:
            same = (before.host, before.port, before.fingerprint) == (after.host, after.port, after.fingerprint)
        if not same:
            raise ValueError("Bitte den API-Key eingeben." if not old["key"] else "Bei neuer Adresse oder neuem Fingerabdruck bitte auch den API-Key neu eingeben.")
        return old["key"]
