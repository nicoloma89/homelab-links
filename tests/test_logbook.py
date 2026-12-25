"""Checks for the network logbook."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from logbook import compare
from server import Discovery


def service(ip, port=80, host='', name='', online=True, **extra):
    address = f'192.168.50.{ip}'
    return {'id':f'{address}:{port}','ip':address,'port':port,'url':f'http://{address}:{port}','hostname':host,'name':name or f'Dienst {ip}-{port}','title':name,'online':online,'lastSeen':'2026-01-01T00:00:00+00:00',**extra}


class LogbookTests(unittest.TestCase):
    def setUp(self):
        self.state, self.scans = {}, 0

    def scan(self, *found):
        """The same bookkeeping as Discovery: missing services stay in the list as offline."""
        self.scans += 1
        current = {s['id']:s for s in found}
        for identity, old in self.state.items():
            current.setdefault(identity, {**old,'online':False})
        entries = compare(self.state, current, f'scan-{self.scans}')
        self.state = current
        return entries

    def kinds(self, entries):
        return [(e['type'],e.get('ip','')[11:],e['count']) for e in entries]

    def test_first_scan_and_single_miss_are_silent(self):
        nas, router = service(2,host='nas.lan'), service(1,host='router')
        self.assertEqual(self.scan(nas, router), [])
        self.assertEqual(self.scan(router), [])
        self.assertEqual(self.scan(nas, router), [])

    def test_silent_device_is_one_entry(self):
        router = service(1,host='router')
        server = [service(3,port,'docker.lan') for port in range(8000,8011)]
        self.scan(router,*server)
        self.scan(router,server[0])  # The last service follows one scan later.
        entries = self.scan(router)
        self.assertEqual(self.kinds(entries), [('gone','3',11)])
        self.assertTrue(entries[0]['whole'])
        self.assertEqual(self.scan(router), [])
        back = self.scan(router,*server)
        self.assertEqual(self.kinds(back), [('back','3',11)])
        self.assertTrue(back[0]['whole'])
        self.assertEqual(back[0]['since'], '2026-01-01T00:00:00+00:00')

    def test_single_service_on_a_running_device(self):
        one, two = service(3,8000,'docker'), service(3,8001,'docker')
        self.scan(one,two); self.scan(one)
        entries = self.scan(one)
        self.assertEqual(self.kinds(entries), [('gone','3',1)])
        self.assertFalse(entries[0]['whole'])

    def test_many_devices_share_one_cause(self):
        router = service(1,host='router')
        devices = [service(n,host=f'esp{n}') for n in range(10,16)]
        self.scan(router,*devices); self.scan(router)
        entries = self.scan(router)
        self.assertEqual([(e['type'],e['count']) for e in entries], [('gone',6)])
        self.assertIn('esp10', entries[0]['devices'])

    def test_scan_without_any_answer_says_nothing(self):
        nas = service(2)
        self.scan(nas)
        for _ in range(4): self.assertEqual(self.scan(), [])
        self.assertEqual(self.scan(nas), [])

    def test_new_device_and_new_service(self):
        router = service(1)
        self.scan(router)
        entries = self.scan(router,service(1,8080),service(5),service(5,81))
        self.assertEqual(sorted((*k,e['whole']) for k,e in zip(self.kinds(entries),entries)), [('new','1',1,False),('new','5',2,True)])

    def test_moved_by_host_name_without_later_outage(self):
        router = service(1)
        self.scan(router,service(5,host='cam.lan'),service(5,81,'cam.lan'))
        entries = self.scan(router,service(9,host='cam.fritz.box'),service(9,81,'cam.fritz.box'))
        self.assertEqual(self.kinds(entries), [('moved','9',2)])
        self.assertFalse(entries[0]['guess'])
        for _ in range(3): self.assertEqual(self.scan(router,service(9,host='cam'),service(9,81,'cam')), [])

    def test_moved_by_page_is_a_guess_and_must_be_unique(self):
        router = service(1)
        self.scan(router,service(5,name='Paperless'))
        entries = self.scan(router,service(9,name='Paperless'))
        self.assertEqual([(e['type'],e['guess']) for e in entries], [('moved',True)])
        self.setUp()
        self.scan(router,service(5,name='Shelly'),service(6,name='Shelly'))
        self.assertEqual(self.kinds(self.scan(router,service(6,name='Shelly'),service(9,name='Shelly'))), [('new','9',1)])

    def test_renamed_ignores_domain_and_missing_dns(self):
        self.scan(service(5,host='esp-1.lan'))
        self.assertEqual(self.scan(service(5,host='ESP-1.fritz.box')), [])
        self.assertEqual(self.scan(service(5,host='')), [])
        self.scan(service(5,host='esp-1.lan'))
        entries = self.scan(service(5,host='flur.lan'))
        self.assertEqual([(e['type'],e['from'],e['to']) for e in entries], [('renamed','esp-1','flur')])

    def test_outages_from_before_the_logbook_are_not_reported(self):
        self.state = {s['id']:s for s in (service(1),service(2,online=False))}
        for _ in range(3): self.assertEqual(self.scan(service(1)), [])

    def test_log_survives_a_restart(self):
        def answer(ip, port, *_): return {'ip':ip,'port':port,'url':f'http://{ip}','title':'Seite','httpStatus':200,'fingerprint':'seite'} if ip in up else None
        def run(scanner):
            scanner.start_scan()
            while scanner.snapshot()['scanning']: time.sleep(.01)
        with tempfile.TemporaryDirectory() as folder, patch('server.probe',side_effect=answer), patch('server.reverse_dns',return_value=''):
            state = Path(folder) / 'scan.json'
            scanner = Discovery('192.168.50.0/30',[80],state_path=state)
            up = {'192.168.50.1'}; run(scanner)
            self.assertIsNone(scanner.snapshot()['lastEvent'])
            up = {'192.168.50.1','192.168.50.2'}; run(scanner)
            self.assertEqual(json.loads(state.read_text())['log'], scanner.log)
            again = Discovery('192.168.50.0/30',[80],state_path=state)
            self.assertEqual([e['type'] for e in again.log], ['new'])
            self.assertEqual(again.snapshot()['lastEvent'], again.log[0]['at'])
            self.assertNotIn('log', again.snapshot())


if __name__ == '__main__':
    unittest.main()
