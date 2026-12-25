"""Checks for the settings that can be changed in the dashboard."""
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import ssl
import stat
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from auth import Auth
from server import Collection, DashboardServer, Discovery
from settings import Settings, clean_search

SEARCH = {"network": "192.168.50.0/29", "ports": "80,443", "interval": 300, "dns": "192.168.50.1"}
NO_NODE64 = {"url": "", "key": "", "domain": "lab", "fingerprint": ""}


class GatewayHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        key = self.headers.get("Authorization", "").removeprefix("Bearer ")
        self.server.keys.append(key)
        body = b"[]"
        self.send_response(200 if key == "node64_richtig" else 401)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class SettingsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.path = self.folder / "settings.json"
        self.start()

    def start(self, node64=NO_NODE64, search=SEARCH):
        self.settings = Settings(self.path, search, node64)
        values = self.settings.values("search")
        self.discovery = Discovery(values["network"], values["ports"].split(","), values["interval"], dns=values["dns"])
        self.auth = Auth(self.folder / "login.json")
        self.server = DashboardServer(("127.0.0.1", 0), self.discovery, Collection(self.folder / "collection.json"), self.auth, self.settings.node64(), settings=self.settings)
        threading.Thread(target=self.server.serve_forever, args=(.02,), daemon=True).start()
        self.addCleanup(self.server.server_close); self.addCleanup(self.server.shutdown)

    def call(self, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        connection.request("POST" if body is not None else "GET", "/api/settings", json.dumps(body) if body is not None else None, {"X-Homelab-Request": "1", **(headers or {})})
        response = connection.getresponse(); data = json.loads(response.read()); connection.close()
        return response.status, data

    def gateway(self):
        if not shutil.which("openssl"):
            self.skipTest("openssl fehlt")
        folder = Path(tempfile.mkdtemp(dir=self.folder))
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=node64", "-keyout", folder / "key.pem", "-out", folder / "cert.pem"], check=True, capture_output=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), GatewayHandler)
        server.keys = []
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(folder / "cert.pem", folder / "key.pem")
        server.socket = context.wrap_socket(server.socket, server_side=True)
        server.url = f"https://127.0.0.1:{server.server_port}"
        server.sha256 = hashlib.sha256(ssl.PEM_cert_to_DER_cert((folder / "cert.pem").read_text())).hexdigest()
        threading.Thread(target=server.serve_forever, args=(.02,), daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        return server

    # ---- search
    def test_search_applies_at_once_and_survives_a_restart(self):
        status, data = self.call({"search": {"dns": " 192.168.50.5, 192.168.50.1", "interval": 600, "ports": "80, 8080 443"}})
        self.assertEqual((status, data["changed"]), (200, {"search": True, "node64": False}))
        self.assertEqual((self.discovery.dns, self.discovery.interval, self.discovery.ports), ("192.168.50.5,192.168.50.1", 600, [80, 443, 8080]))
        self.start(search={**SEARCH, "network": "192.168.50.0/28", "interval": 900})
        self.assertEqual((self.discovery.dns, self.discovery.interval), ("192.168.50.5,192.168.50.1", 600))
        self.assertEqual(str(self.discovery.network), "192.168.50.0/28")  # Untouched values follow the environment.
        self.assertEqual(self.call({"reset": "search"})[1]["search"]["interval"], 900)
        self.assertEqual((self.discovery.interval, self.discovery.dns), (900, "192.168.50.1"))

    def test_invalid_values_change_nothing(self):
        for change in ({"network": "8.8.8.0/24"}, {"network": "192.168.0.0/16"}, {"network": "zuhause"}, {"network": "::1/128"}, {"ports": ""}, {"ports": "80,abc"}, {"ports": "70000"}, {"ports": "0"},
                       {"ports": ",".join(map(str, range(1, 66)))}, {"interval": 5}, {"interval": None}, {"interval": "x"}, {"dns": "router"}, {"dns": "1.1.1.1,1.1.1.2,1.1.1.3,1.1.1.4"}):
            with self.subTest(change=change):
                status, data = self.call({"search": change})
                self.assertEqual(status, 400); self.assertTrue(data["error"])
        for body in ({}, [], {"search": []}, {"reset": "alles"}):
            with self.subTest(body=body): self.assertEqual(self.call(body)[0], 400)
        self.assertFalse(self.path.exists())
        self.assertEqual(str(self.discovery.network), SEARCH["network"])

    def test_clean_values_match_the_environment(self):
        self.assertEqual(clean_search(SEARCH), SEARCH)

    def test_only_what_is_still_searched_is_kept(self):
        service = lambda ip, port: {"id": f"{ip}:{port}", "ip": ip, "port": port}
        self.discovery.status["services"] = [service("192.168.50.2", 80), service("192.168.50.2", 443), service("192.168.50.6", 80)]
        self.discovery.log = [{"at": "a", "ip": "192.168.50.2"}, {"at": "b", "ip": "192.168.50.6"}]
        self.discovery.configure("192.168.50.0/30", [80], 300, "")
        self.assertEqual([s["id"] for s in self.discovery.snapshot()["services"]], ["192.168.50.2:80"])
        self.assertEqual((self.discovery.log, self.discovery.status["lastEvent"]), ([{"at": "a", "ip": "192.168.50.2"}], "a"))

    def test_running_search_with_old_values_is_dropped(self):
        gate = threading.Event()
        def slow(ip, port, *args):
            gate.wait(3)
            return {"ip": ip, "port": port, "url": f"http://{ip}:{port}", "title": "x", "httpStatus": 200, "fingerprint": "x"}
        with patch("server.probe", side_effect=slow), patch("server.reverse_dns", return_value=""):
            self.discovery.start_scan()
            self.assertEqual(self.call({"search": {"network": "192.168.60.0/30"}})[0], 200)
            gate.set()
            deadline = time.monotonic() + 5
            while self.discovery.snapshot()["scanning"] and time.monotonic() < deadline: time.sleep(.01)
        state = self.discovery.snapshot()
        self.assertEqual((state["scanning"], state["services"], state["nextScan"], state["lastScan"]), (False, [], None, None))

    def test_damaged_file_falls_back_to_the_environment(self):
        self.path.write_text("{")
        with self.assertLogs("homelab.settings", "ERROR"): self.start()
        self.assertEqual(self.settings.values("search"), SEARCH)

    # ---- Node64
    def test_node64_is_checked_before_saving(self):
        gateway = self.gateway()
        status, data = self.call({"node64": {"url": gateway.url, "key": "node64_falsch"}})
        self.assertEqual(status, 502); self.assertIsNone(self.server.node64)
        self.assertEqual([p.name for p in self.folder.glob("*.json")], [])
        status, data = self.call({"node64": {"url": gateway.url, "key": "node64_richtig", "domain": "Haus"}})
        self.assertEqual((status, data["node64"]), (200, {"url": gateway.url, "domain": "haus", "fingerprint": "", "hasKey": True}))
        self.assertNotIn("node64_richtig", json.dumps(self.call()[1]))
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual(json.loads((self.folder / "node64-certificate.json").read_text())["sha256"], gateway.sha256)
        self.start()
        self.assertEqual(self.server.node64.domain, "haus")
        self.assertEqual(self.call({"node64": {"url": ""}})[1]["node64"]["hasKey"], False)
        self.assertIsNone(self.server.node64)
        self.assertNotIn("node64_richtig", self.path.read_text())

    def test_stored_key_never_reaches_another_gateway(self):
        own, foreign = self.gateway(), self.gateway()
        self.start(node64={"url": own.url, "key": "node64_richtig", "domain": "lab", "fingerprint": own.sha256})
        self.assertEqual(self.call({"node64": {"url": foreign.url, "fingerprint": foreign.sha256}})[0], 400)
        self.assertEqual(self.call({"node64": {"url": own.url, "fingerprint": ""}})[0], 400)
        self.assertEqual(self.call({"node64": {"url": foreign.url, "fingerprint": own.sha256, "key": "node64_neu"}})[0], 502)
        self.assertEqual(foreign.keys, [])
        colons = ":".join(own.sha256[i:i + 2] for i in range(0, 64, 2)).upper()
        self.assertEqual(self.call({"node64": {"url": own.url, "domain": "heim", "fingerprint": colons}})[0], 200)
        self.assertEqual(own.keys, ["node64_richtig"])
        self.assertEqual(self.call({"reset": "node64"})[1]["node64"]["domain"], "lab")

    # ---- access
    def test_login_and_own_page_are_required(self):
        change = {"search": {"interval": 600}}
        page = {"Host": "192.168.50.10", "Origin": "http://192.168.50.10"}
        self.assertEqual(self.call(change, {"X-Homelab-Request": "0"})[0], 403)
        self.assertEqual(self.call(change, {"Host": "192.168.50.10", "Origin": "http://boese.example"})[0], 403)
        cookie = self.auth.handle("set-password", {"password": "nur-ein-test"}, {**page, "X-Homelab-Request": "1"})[1].split(";")[0]
        self.assertEqual(self.call(change, page)[0], 401)  # Even while the login is switched off.
        self.assertEqual(self.discovery.interval, 300)
        self.assertEqual(self.call(change, {**page, "Cookie": cookie})[0], 200)
        self.auth.handle("settings", {"enabled": True}, {**page, "Cookie": cookie})
        self.assertEqual(self.call(None, page)[0], 401)
        self.assertEqual(self.call(None, {**page, "Cookie": cookie})[0], 200)


if __name__ == "__main__":
    unittest.main()
