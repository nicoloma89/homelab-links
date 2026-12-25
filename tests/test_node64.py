"""Checks for readable intranet names, against an in-memory gateway."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest

from node64 import Node64, Node64Error
from server import Collection, DashboardServer, Discovery
from settings import Settings

LAN = {"access_list": {"id": 7, "satisfy_any": False, "rules": [{"action": "allow", "cidr": "192.168.50.0/24"}, {"action": "deny", "cidr": "all"}]}}
LINK = {"id": "a", "url": "http://192.168.50.20:5000/ui?x=1", "alias": ""}


class FakeGateway(Node64):
    def __init__(self, **options):
        super().__init__("https://192.168.50.2:8080", "node64_test", **options)
        self.hosts, self.records, self.access, self.fail, self.count = [], [], [LAN], None, 0
        self.certificates, self.open, self.edge = [], {443}, {"https_port": 443, "public_port": 0}

    def _reachable(self, gateway, port):
        return port in self.open

    def request(self, method, path, body=None):
        if self.fail == (method, path):
            raise Node64Error("kaputt")
        table = {"/cdn64/hosts": self.hosts, "/dns64/records": self.records, "/cdn64/access-lists": self.access, "/certs": self.certificates}
        if path == "/edge":
            return {"config": self.edge}
        if method == "GET":
            return list(table[path])
        if method == "POST":
            self.count += 1
            table[path].append({"enabled": True, **body, "id": self.count})
            return table[path][-1]
        base, _, identity = path.partition("?")[0].rpartition("/")
        table[base][:] = [entry for entry in table[base] if entry["id"] != int(identity)]


class Node64Tests(unittest.TestCase):
    def test_creates_lan_only_host_and_record(self):
        gateway = FakeGateway()
        self.assertEqual(gateway.create(LINK, "Frigate"), "http://frigate.lab/ui?x=1")
        host, record = gateway.hosts[0], gateway.records[0]
        self.assertEqual((host["names"], host["target_host"], host["target_port"], host["access_list_id"]), (["frigate.lab"], "192.168.50.20", 5000, 7))
        self.assertEqual((record["name"], record["value"]), ("frigate.lab", "192.168.50.2"))

    def test_https_services_keep_https(self):
        gateway, link = FakeGateway(), {**LINK, "url": "https://192.168.50.10:8006/"}
        alias = gateway.create(link, "proxmox")
        self.assertEqual(alias, "https://proxmox.lab/")
        self.assertEqual((gateway.certificates[0]["names"], gateway.certificates[0]["source"]), (["proxmox.lab"], "self"))
        self.assertEqual((gateway.hosts[0]["cert_id"], gateway.hosts[0]["force_ssl"]), (gateway.certificates[0]["id"], True))
        self.assertTrue(gateway.remove({**link, "alias": alias}))
        self.assertEqual((gateway.hosts, gateway.records, gateway.certificates), ([], [], []))

    def test_matching_certificate_is_used_and_kept(self):
        gateway, link = FakeGateway(), {**LINK, "url": "https://192.168.50.10:8006/"}
        gateway.certificates = [{"id": 50, "names": ["*.lab"], "source": "ca", "status": "valid"}]
        alias = gateway.create(link, "proxmox")
        self.assertEqual(gateway.hosts[0]["cert_id"], 0)
        gateway.remove({**link, "alias": alias})
        self.assertEqual(len(gateway.certificates), 1)
        gateway.create(link, "proxmox")
        gateway.hosts[0]["cert_id"] = 50  # Chosen by hand in Node64.
        gateway.remove({**link, "alias": alias})
        self.assertEqual((gateway.hosts, len(gateway.certificates)), ([], 1))

    def test_address_and_redirect_use_the_reachable_port(self):
        link = {**LINK, "url": "https://192.168.50.10:8006/"}
        for ports, public, address, redirect in (({8444}, 0, "https://proxmox.lab:8444/", True), ({443}, 0, "https://proxmox.lab/", False), ({443}, 443, "https://proxmox.lab/", True)):
            gateway = FakeGateway()
            gateway.open, gateway.edge = ports, {"https_port": 8444, "public_port": public}
            with self.subTest(ports=ports, public=public):
                self.assertEqual(gateway.create(link, "proxmox"), address)
                self.assertEqual(gateway.create(link, "proxmox"), address)  # Already there.
                self.assertEqual((len(gateway.hosts), gateway.hosts[0]["force_ssl"]), (1, redirect))

    def test_https_needs_an_open_port_and_leaves_nothing_behind(self):
        gateway, link = FakeGateway(), {**LINK, "url": "https://192.168.50.10:8006/"}
        gateway.open = set()
        with self.assertRaisesRegex(Node64Error, "443"):
            gateway.create(link, "proxmox")
        gateway.open = {443}
        for step in ("/certs", "/cdn64/hosts", "/dns64/records"):
            gateway.fail = ("POST", step)
            with self.subTest(step=step), self.assertRaises(Node64Error):
                gateway.create(link, "proxmox")
            self.assertEqual((gateway.hosts, gateway.records, gateway.certificates), ([], [], []))

    def test_refuses_without_lan_only_access_list(self):
        rules = [[], [{"action": "allow", "cidr": "192.168.50.0/24"}], [{"action": "allow", "cidr": "0.0.0.0/0"}, {"action": "deny", "cidr": "all"}],
                 [{"action": "allow", "cidr": "all"}, {"action": "deny", "cidr": "all"}], [{"action": "allow", "cidr": "10.0.0.0/8"}, {"action": "deny", "cidr": "all"}]]
        for entry in rules:
            gateway = FakeGateway()
            gateway.access = [{"access_list": {"id": 1, "satisfy_any": False, "rules": entry}}]
            with self.subTest(rules=entry), self.assertRaises(Node64Error):
                gateway.create(LINK, "frigate")
            self.assertEqual(gateway.hosts, [])

    def test_only_lan_targets_and_plain_names(self):
        for url in ["http://example.com", "http://8.8.8.8", "http://127.0.0.1:8080", "https://192.168.50.2:8080"]:
            with self.subTest(url=url), self.assertRaises(Node64Error):
                FakeGateway().create({**LINK, "url": url}, "x")
        for name in ["", "a.b", "-a", "*", "a/b", "ä", "example.com"]:
            with self.subTest(name=name), self.assertRaises(Node64Error):
                FakeGateway().create(LINK, name)

    def test_failed_record_leaves_no_host(self):
        gateway = FakeGateway()
        gateway.fail = ("POST", "/dns64/records")
        with self.assertRaises(Node64Error):
            gateway.create(LINK, "frigate")
        self.assertEqual(gateway.hosts, [])

    def test_foreign_names_are_kept(self):
        gateway = FakeGateway()
        gateway.hosts = [{"id": 90, "kind": "proxy", "names": ["frigate.lab"], "enabled": True, "scheme": "http", "target_host": "192.168.50.20", "target_port": 5000}]
        gateway.records = [{"id": 91, "name": "frigate.lab", "type": "A", "value": "192.168.50.2", "enabled": True}]
        with self.assertRaises(Node64Error):
            gateway.create({**LINK, "url": "http://192.168.50.21"}, "frigate")
        alias = gateway.create(LINK, "frigate")  # Same target: use what is already there.
        self.assertFalse(gateway.remove({**LINK, "alias": alias}))
        self.assertEqual((len(gateway.hosts), len(gateway.records)), (1, 1))

    def test_removes_only_for_the_owning_link(self):
        gateway = FakeGateway()
        alias = gateway.create(LINK, "frigate")
        self.assertFalse(gateway.remove({**LINK, "id": "b", "alias": alias}))
        self.assertTrue(gateway.remove({**LINK, "alias": alias}))
        self.assertEqual((gateway.hosts, gateway.records), ([], []))

    def test_changed_certificate_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            gateway = FakeGateway(pin_path=Path(directory) / "pin.json")
            gateway._check_certificate(b"one")
            gateway._check_certificate(b"one")
            with self.assertRaises(Node64Error):
                gateway._check_certificate(b"two")

    def test_bad_environment_only_disables_the_feature(self):
        empty = {"url": "", "key": "", "domain": "lab", "fingerprint": ""}
        self.assertIsNone(Settings("/nonexistent/settings.json", {}, empty).node64())
        with self.assertLogs("homelab.settings", "ERROR"):
            self.assertIsNone(Settings("/nonexistent/settings.json", {}, {**empty, "url": "http://192.168.50.2", "key": "node64_x"}).node64())


class IntranetApiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.store = Collection(Path(folder.name) / "collection.json")
        self.store.apply({"upsert": [{"id": "a", "name": "Frigate", "url": "http://192.168.50.20:5000"}]})
        self.gateway = FakeGateway()
        self.server = DashboardServer(("127.0.0.1", 0), Discovery("192.168.50.0/30", [80]), self.store, node64=self.gateway)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close); self.addCleanup(self.server.shutdown)

    def call(self, method, path, body=None, headers={"X-Homelab-Request": "1"}):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        connection.request(method, path, json.dumps(body) if body else None, headers)
        response = connection.getresponse(); data = json.loads(response.read()); connection.close()
        return response.status, data

    def name(self, name):
        status, data = self.call("POST", "/api/intranet", {"id": "a", "name": name})
        return status, data["links"][0]["alias"] if status == 200 else data["error"]

    def test_set_rename_move_and_remove(self):
        self.assertEqual(self.name("frigate"), (200, "http://frigate.lab/"))
        self.assertEqual(self.name("kameras"), (200, "http://kameras.lab/"))
        self.assertEqual([host["names"] for host in self.gateway.hosts], [["kameras.lab"]])
        # An older page does not know the field; the name survives its change.
        self.store.apply({"upsert": [{"id": "a", "name": "Frigate", "url": "http://192.168.50.21:5000"}]})
        self.assertEqual(self.name("kameras"), (200, "http://kameras.lab/"))
        self.assertEqual([host["target_host"] for host in self.gateway.hosts], ["192.168.50.21"])
        self.assertEqual(self.name(""), (200, ""))
        self.assertEqual((self.gateway.hosts, self.gateway.records), ([], []))

    def test_errors_and_foreign_pages(self):
        self.assertEqual(self.name("a.b")[0], 400)
        self.assertEqual(self.call("POST", "/api/intranet", {"id": "x", "name": "y"})[0], 404)
        self.assertEqual(self.call("POST", "/api/intranet", {"id": "a", "name": "y"}, {})[0], 403)
        self.assertEqual(self.gateway.hosts, [])

    def test_only_available_when_configured(self):
        self.assertEqual(self.call("GET", "/api/config")[1]["intranetDomain"], "lab")
        self.server.node64 = None
        self.assertIsNone(self.call("GET", "/api/config")[1]["intranetDomain"])
        self.assertEqual(self.call("POST", "/api/intranet", {"id": "a", "name": "y"})[0], 404)


if __name__ == "__main__":
    unittest.main()
