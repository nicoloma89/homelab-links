"""Checks for readable intranet names, against an in-memory gateway."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from node64 import Node64, Node64Error

LAN = {"access_list": {"id": 7, "satisfy_any": False, "rules": [{"action": "allow", "cidr": "192.168.50.0/24"}, {"action": "deny", "cidr": "all"}]}}
LINK = {"id": "a", "url": "http://192.168.50.20:5000/ui?x=1", "alias": ""}


class FakeGateway(Node64):
    def __init__(self, **options):
        super().__init__("https://192.168.50.2:8080", "node64_test", **options)
        self.hosts, self.records, self.access, self.fail, self.count = [], [], [LAN], None, 0

    def request(self, method, path, body=None):
        if self.fail == (method, path):
            raise Node64Error("kaputt")
        table = {"/cdn64/hosts": self.hosts, "/dns64/records": self.records, "/cdn64/access-lists": self.access}
        if method == "GET":
            return list(table[path])
        if method == "POST":
            self.count += 1
            table[path].append({"enabled": True, **body, "id": self.count})
            return table[path][-1]
        base, _, identity = path.rpartition("/")
        table[base][:] = [entry for entry in table[base] if entry["id"] != int(identity)]


class Node64Tests(unittest.TestCase):
    def test_creates_lan_only_host_and_record(self):
        gateway = FakeGateway()
        self.assertEqual(gateway.create(LINK, "Frigate"), "http://frigate.lab/ui?x=1")
        host, record = gateway.hosts[0], gateway.records[0]
        self.assertEqual((host["names"], host["target_host"], host["target_port"], host["access_list_id"]), (["frigate.lab"], "192.168.50.20", 5000, 7))
        self.assertEqual((record["name"], record["value"]), ("frigate.lab", "192.168.50.2"))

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
        with patch.dict("os.environ", {"NODE64_URL": "", "NODE64_API_KEY": ""}):
            self.assertIsNone(Node64.from_environment(None))
        with patch.dict("os.environ", {"NODE64_URL": "http://192.168.50.2", "NODE64_API_KEY": "node64_x"}), self.assertLogs("homelab.node64", "ERROR"):
            self.assertIsNone(Node64.from_environment(None))


if __name__ == "__main__":
    unittest.main()
