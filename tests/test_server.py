"""Regression checks for LAN discovery, HTTP verification and the local API."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from datetime import datetime, timezone
from pathlib import Path
import struct
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from server import Collection, DashboardServer, Discovery, count_day, endpoint_key, host_allowed, host_names, identify, probe, read_dns_name, validate_network


class ApplianceHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(302)
            self.send_header('Location', '/login')
            self.end_headers()
        elif self.path == '/external':
            self.send_response(302)
            self.send_header('Location', 'http://example.invalid/login')
            self.end_headers()
        elif self.path == '/self':
            self.send_response(200)
            self.send_header('X-Homelab-Dashboard', '1')
            self.end_headers()
        else:
            body = b'<html><title>Preismonitor &amp; Preise</title></html>'
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *args):
        pass


class DiscoveryTests(unittest.TestCase):
    def result(self, body='', title='Project Alpha', port=8080):
        return {'ip':'192.168.50.10','port':port,'url':f'http://192.168.50.10:{port}','title':title,'httpStatus':200,'fingerprint':body.lower()}

    def test_only_bounded_private_subnets(self):
        self.assertEqual(str(validate_network('192.168.50.45/24')), '192.168.50.0/24')
        for invalid in ['8.8.8.0/24','127.0.0.0/24','169.254.0.0/24','192.168.0.0/16','::1/128']:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_network(invalid)

    def test_ports_are_validated(self):
        for ports in [[], [0], [65536], list(range(1,66))]:
            with self.subTest(ports=ports), self.assertRaises(ValueError):
                Discovery('192.168.50.0/30', ports)

    def test_endpoint_includes_port_but_ignores_path(self):
        self.assertEqual(endpoint_key('http://192.168.50.1/admin'), ('192.168.50.1',80))
        self.assertEqual(endpoint_key('https://192.168.50.10:9443/#!/auth'), ('192.168.50.10',9443))

    def test_host_machine_name_does_not_override_project(self):
        service = identify(self.result('Preismonitor Dashboard', 'Preismonitor', 8090), 'docker-host.fritz.box', {})
        self.assertEqual(service['name'],'Preismonitor')
        self.assertEqual(service['kind'],'Projekt')
        other = identify(self.result('', 'Beispielprojekt', 3080), 'docker-host.fritz.box', {})
        self.assertEqual(other['name'],'Beispielprojekt')

    def test_appliance_host_does_not_override_other_software(self):
        service = identify(self.result('Portainer', 'Portainer', 9443), 'frigate.fritz.box', {})
        self.assertEqual(service['name'],'Portainer')
        self.assertEqual(service['kind'],'Server')

    def test_unknown_esp_and_camera_are_suggested(self):
        esp = identify(self.result('', 'Sensor'), 'ESP-123ABC.fritz.box', {})
        self.assertEqual(esp['kind'],'ESP')
        self.assertEqual(esp['name'],'ESP-123ABC')
        cam = identify(self.result('', 'Camera'), 'DoorCam.fritz.box', {})
        self.assertEqual(cam['group'],'Kameras')
        self.assertEqual(cam['name'],'DoorCam')

    def test_known_paths_and_groups_are_preserved(self):
        hints = {('192.168.50.10',8080):{'name':'Custom Project','group':'Privat','subgroup':'Kameras','url':'http://192.168.50.10:8080/admin'}}
        service = identify(self.result('Portainer'), 'host.fritz.box', hints)
        self.assertEqual(service['url'], hints[('192.168.50.10',8080)]['url'])
        self.assertEqual(service['group'],'Privat')
        self.assertEqual(service['subgroup'],'Kameras')
        self.assertEqual(service['name'],'Custom Project')

    def test_login_wording_is_removed_from_names(self):
        for title, name in [('Anmelden - Open Archiver','Open Archiver'),('Togetly · Anmelden','Togetly'),('Welcome back | Baserow','Baserow'),('Naturstein & Design','Naturstein & Design')]:
            with self.subTest(title=title):
                service = identify(self.result('', title), 'host.fritz.box', {})
                self.assertEqual(service['name'],name)
                self.assertEqual(service['group'],'Anwendungen')
        self.assertEqual(identify(self.result('', 'Anmelden'), 'host.fritz.box', {})['name'],'host · 8080')

    def test_title_fingerprints_ignore_page_body(self):
        self.assertEqual(identify(self.result('grafana', 'Mein Projekt'), '', {})['name'],'Mein Projekt')
        self.assertEqual(identify(self.result('', 'Grafana'), 'iobroker.fritz.box', {})['group'],'Infra')

    def test_proxmox_nodes_are_distinguishable(self):
        self.assertEqual(identify(self.result('pve2 - Proxmox Virtual Environment', 'pve2 - Proxmox Virtual Environment', 8006), '', {})['name'],'Proxmox pve2')
        self.assertEqual(identify(self.result('proxmox backup', 'pbs2 - Proxmox Backup Server', 8007), '', {})['name'],'Proxmox Backup pbs2')

    def test_tags_are_comma_separated(self):
        self.assertIn('Smart Home', [t.strip() for t in identify(self.result('esphome', 'ESPHome'), '', {})['tags'].split(',')])

    def test_dns_compression_and_cycles(self):
        packet = b'\x03ESP\x05local\0' + b'\xc0\x00'
        self.assertEqual(read_dns_name(packet,11)[0],'ESP.local')
        with self.assertRaises(ValueError):
            read_dns_name(b'\xc0\x00',0)

    def test_actual_http_and_safe_redirects(self):
        server = ThreadingHTTPServer(('127.0.0.1',0),ApplianceHandler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        port = server.server_address[1]
        try:
            result = probe('127.0.0.1',port)
            self.assertEqual(result['title'],'Preismonitor & Preise')
            self.assertEqual(result['httpStatus'],200)
            external = probe('127.0.0.1',port,path='/external')
            self.assertEqual(external['httpStatus'],302)
            self.assertIsNone(probe('127.0.0.1',port,path='/self'))
        finally:
            server.shutdown()
            server.server_close()

    def test_non_http_socket_is_not_a_web_interface(self):
        with patch('server.http.client.HTTPConnection') as connection:
            connection.return_value.getresponse.side_effect = http.client.BadStatusLine('SSH-2.0-test')
            self.assertIsNone(probe('192.168.50.25',22))

    def test_repeated_scan_retains_offline_devices_and_first_seen(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)/'scan.json'
            scanner = Discovery('192.168.50.0/30',[80],state_path=state)
            original = self.result('ESPHome','ESPHome',80)
            original['ip']='192.168.50.1'
            original['url']='http://192.168.50.1'
            with patch('server.probe', side_effect=[original,None]), patch('server.reverse_dns',return_value='new-esp.local'):
                self.assertTrue(scanner.start_scan())
                self.wait_scan(scanner)
            first = scanner.snapshot()['services'][0]
            self.assertTrue(first['online'])
            with patch('server.probe',return_value=None):
                scanner.start_scan()
                self.wait_scan(scanner)
            second = scanner.snapshot()['services'][0]
            self.assertFalse(second['online'])
            self.assertEqual(second['firstSeen'],first['firstSeen'])
            reloaded = Discovery('192.168.50.0/30',[80],state_path=state)
            self.assertEqual(reloaded.snapshot()['services'][0]['id'],first['id'])

    def test_reachability_history_and_forgotten_devices(self):
        days = {}
        for number in range(1, 20):
            days = count_day(days, f'2026-01-{number:02}', number % 2)
        self.assertEqual(len(days), 14)
        self.assertEqual(count_day({'2026-01-01':[1,1]}, '2026-01-01', False), {'2026-01-01':[1,2]})
        scanner = Discovery('192.168.50.0/30',[80])
        recent = datetime.fromtimestamp(time.time() - 5*86400, timezone.utc).isoformat(timespec='seconds')
        scanner.status['services'] = [{'id':'old','ip':'192.168.50.1','port':80,'lastSeen':'2020-01-01T00:00:00+00:00'},{'id':'new','ip':'192.168.50.2','port':80,'lastSeen':recent}]
        with patch('server.probe',return_value=None):
            scanner.start_scan(); self.wait_scan(scanner)
        services = scanner.snapshot()['services']
        self.assertEqual([s['id'] for s in services],['new'])
        self.assertEqual(list(services[0]['days'].values()),[[0,1]])

    def test_overlapping_scans_are_rejected(self):
        scanner = Discovery('192.168.50.0/30',[80])
        gate = threading.Event()
        def slow_probe(*args):
            gate.wait(2)
        with patch('server.probe',side_effect=slow_probe):
            self.assertTrue(scanner.start_scan())
            self.assertFalse(scanner.start_scan())
            gate.set()
            self.wait_scan(scanner)

    def test_api_security_and_static_allowlist(self):
        scanner = Discovery('192.168.50.0/30',[80])
        server = DashboardServer(('127.0.0.1',0),scanner)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        connection = http.client.HTTPConnection(*server.server_address,timeout=3)
        try:
            for path,status in [('/api/config',200),('/api/health',200),('/api/discovery',200),('/server.py',404),('/../server.py',404),('/languages/list.js',200),('/languages/en.json',200),('/languages/xx.json',404),('/languages/../../.env',404),('/languages/..%2fapp.json',404)]:
                connection.request('GET',path)
                response = connection.getresponse()
                self.assertEqual(response.status,status)
                response.read()
            for headers in [{},{'X-Homelab-Request':'1','Origin':'https://other.invalid'}]:
                connection.request('POST','/api/scan',headers=headers)
                response = connection.getresponse()
                self.assertEqual(response.status,403)
                response.read()
            with patch.object(scanner,'start_scan',return_value=True):
                connection.request('POST','/api/scan',headers={'X-Homelab-Request':'1'})
                response = connection.getresponse()
                self.assertEqual(response.status,202)
                self.assertTrue(json.loads(response.read())['started'])
        finally:
            connection.close()
            server.shutdown()
            server.server_close()

    def test_foreign_host_names_are_refused(self):
        for host in ['192.168.50.10','192.168.50.10:8765','[::1]:8765','localhost:8765','server','home.lab','HOME.LAB.','lab.example.com:443']:
            with self.subTest(host=host): self.assertTrue(host_allowed(host, host_names(' Lab.example.com, ')))
        for host in [None,'','evil.example','evil.example:80','home.lab.evil.example','192.168.50.10.evil.example','user@evil.example','[::1','lab.example.com']:
            with self.subTest(host=host): self.assertFalse(host_allowed(host))
        server = DashboardServer(('127.0.0.1',0),Discovery('192.168.50.0/30',[80]),hosts=host_names('lab.example.com'))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        def call(method, path, host):
            connection = http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
            connection.request(method,path,headers={'Host':host,'Origin':'http://'+host,'X-Homelab-Request':'1'})
            response = connection.getresponse(); response.read(); connection.close()
            return response.status
        with patch.object(server.discovery,'start_scan',return_value=True) as scan:
            for method, path in [('GET','/api/discovery'),('GET','/api/config'),('GET','/discovered.json'),('POST','/api/scan')]:
                with self.subTest(path=path): self.assertEqual(call(method,path,'evil.example'),403)
            scan.assert_not_called()
            self.assertEqual(call('GET','/api/discovery','lab.example.com'),200)
            self.assertEqual(call('POST','/api/scan','lab.example.com'),202)

    def test_pwa_manifest_and_icons(self):
        root = Path(__file__).resolve().parent.parent / 'web'
        manifest = json.loads((root / 'manifest.webmanifest').read_text())
        self.assertEqual(manifest['id'], '/')
        self.assertEqual(manifest['display'], 'standalone')
        self.assertTrue(manifest['start_url'].startswith('/'))
        self.assertEqual(manifest['scope'], '/')
        self.assertFalse(manifest['prefer_related_applications'])
        for size in (192, 512):
            data = (root / f'icons/app-{size}.png').read_bytes()
            self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
            self.assertEqual(struct.unpack('!II', data[16:24]), (size, size))

    def wait_scan(self, scanner):
        deadline = time.monotonic()+3
        while scanner.snapshot()['scanning'] and time.monotonic()<deadline:
            time.sleep(.01)
        self.assertFalse(scanner.snapshot()['scanning'])
        self.assertIsNone(scanner.snapshot()['error'])


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'collection.json'
        self.store = Collection(self.path)

    def link(self, number=1, **values):
        return {'id':f'id{number}','name':f'Dienst {number}','url':f'http://192.168.50.{number}/','group':'Infra',**values}

    def test_changes_from_two_devices_are_both_kept(self):
        self.assertFalse(self.store.snapshot()['initialized'])
        self.store.apply({'upsert':[self.link(1), self.link(2)]})
        self.store.apply({'upsert':[self.link(1, favorite=True)]})
        self.store.apply({'upsert':[self.link(3)], 'remove':['id2']})
        links = {item['id']:item for item in self.store.snapshot()['links']}
        self.assertEqual(set(links),{'id1','id3'})
        self.assertTrue(links['id1']['favorite'])
        self.assertEqual(Collection(self.path).snapshot()['links'], self.store.snapshot()['links'])

    def test_unsafe_or_invalid_changes_store_nothing(self):
        self.store.apply({'upsert':[self.link(1)]})
        before = self.store.snapshot()
        for change in [[], {'upsert':[self.link(2), self.link(3, url='javascript:alert(1)')]}, {'upsert':[self.link(2, url='http://user:pw@host/')]}, {'upsert':[self.link(2, name='')]}, {'upsert':[self.link(2, id='')]}, {'open':'file:///etc/passwd'}, {'upsert':[self.link(n) for n in range(2001)]}]:
            with self.subTest(change=str(change)[:60]), self.assertRaises(ValueError):
                self.store.apply(change)
        self.assertEqual(self.store.snapshot(), before)

    def test_clicks_accumulate_and_fade(self):
        url = 'http://192.168.50.1/'
        month_ago = int(time.time() * 1000) - Collection.HALF_LIFE
        self.store.apply({'usage':{url:{'score':4,'last':month_ago}}})
        self.store.apply({'open':url})
        self.assertAlmostEqual(self.store.snapshot()['usage'][url]['score'], 3, places=2)
        self.assertEqual(self.store.apply({'resetUsage':True})['usage'], {})

    def test_ignored_can_be_restored(self):
        self.store.apply({'ignore':['http://a','http://b','http://a']})
        self.assertEqual(self.store.apply({'unignore':['http://a']})['ignored'], ['http://b'])

    def test_damaged_file_is_restored_from_backup(self):
        self.store.apply({'upsert':[self.link(1)]})
        self.store.apply({'upsert':[self.link(2)]})  # Backup contains the state before this.
        self.path.write_text('{kaputt')
        self.assertEqual([item['id'] for item in Collection(self.path).snapshot()['links']], ['id1'])
        self.path.write_text('{kaputt')
        for backup in Path(self.folder.name).glob('collection-*.json'):
            backup.write_text('x')
        with self.assertRaises(SystemExit):
            Collection(self.path)
        self.assertEqual(self.path.read_text(), '{kaputt')

    def test_api_requires_own_page_and_reports_errors(self):
        server = DashboardServer(('127.0.0.1',0), Discovery('192.168.50.0/30',[80]), self.store)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        def post(body, headers):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
            connection.request('POST','/api/collection',body,headers)
            response = connection.getresponse(); data = json.loads(response.read()); connection.close()
            return response.status, data
        own = {'X-Homelab-Request':'1'}
        good = json.dumps({'upsert':[self.link(1)]})
        self.assertEqual(post(good,{})[0],403)
        self.assertEqual(post(good,{**own,'Origin':'http://evil.example'})[0],403)
        self.assertEqual(self.store.snapshot()['links'],[])
        self.assertEqual(post('{',own)[0],400)
        status, data = post(good,own)
        self.assertEqual((status,len(data['links'])),(200,1))
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
        connection.request('GET','/api/discovery'); body = json.loads(connection.getresponse().read()); connection.close()
        self.assertEqual(body['collectionVersion'], f"{data['epoch']}:{data['version']}")


if __name__ == '__main__':
    unittest.main()
