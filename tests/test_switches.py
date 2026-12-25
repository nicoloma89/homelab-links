"""Checks for switching devices, against small stand-ins of every supported kind."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from auth import Auth
from server import Collection, DashboardServer, Discovery
from switches import SwitchError, switch

NETWORK = ipaddress.ip_network('127.0.0.0/24')


class DeviceHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        device, url = self.server, urlsplit(self.path)
        query = {key:value[0] for key,value in parse_qs(url.query).items()}
        device.calls.append(self.command + ' ' + self.path)
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or '{}')
        state, answer = device.state, None
        channel = int(query.get('id',0))
        if device.kind == 'locked': return self.answer(401,{})
        if device.kind == 'other': return self.answer(200,'<html>')
        if device.kind == 'shelly2' and url.path == '/rpc/Switch.GetStatus' and channel < len(state): answer = {'id':channel,'output':state[channel]}
        if device.kind == 'shelly2' and url.path == '/rpc/Switch.Set': answer = {'was_on':state[channel]}; self.set(channel,query['on'] == 'true')
        if device.kind == 'shelly1' and url.path == '/relay/0':
            if 'turn' in query: self.set(0,query['turn'] == 'on')
            answer = {'ison':state[0]}
        if device.kind == 'wled' and url.path == '/json/state':
            if self.command == 'POST': self.set(0,body['on']); answer = {'success':True}
            else: answer = {'on':state[0],'bri':128}
        if device.kind == 'tasmota' and url.path == '/cm':
            name, _, value = query['cmnd'].partition(' ')
            channel = int(name.removeprefix('Power')) - 1
            if value: self.set(channel,value == 'on')
            answer = {'POWER' if len(state) == 1 else name.upper():'ON' if state[channel] else 'OFF'} if channel < len(state) else {'Command':'Unknown'}
        self.answer(200 if answer else 404,answer or {'code':404})

    do_POST = do_GET

    def set(self, channel, on):
        if not self.server.stuck: self.server.state[channel] = on

    def answer(self, status, data):
        raw = json.dumps(data).encode() if isinstance(data, dict) else data.encode()
        self.send_response(status); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)

    def log_message(self, *args):
        pass


class SwitchTests(unittest.TestCase):
    def device(self, kind, state=(False,), stuck=False):
        server = ThreadingHTTPServer(('127.0.0.1',0), DeviceHandler)
        server.kind, server.state, server.stuck, server.calls = kind, list(state), stuck, []
        server.url = f'http://127.0.0.1:{server.server_port}/'
        threading.Thread(target=server.serve_forever,args=(.02,),daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        return server

    def test_every_supported_kind(self):
        for kind in ('shelly2','shelly1','wled','tasmota'):
            with self.subTest(kind=kind):
                device = self.device(kind)
                self.assertFalse(switch(device.url,0,True,NETWORK)); self.assertEqual(device.state,[True])
                self.assertTrue(switch(device.url,0,False,NETWORK)); self.assertEqual(device.state,[False])

    def test_second_output(self):
        for kind in ('shelly2','tasmota'):
            with self.subTest(kind=kind):
                device = self.device(kind,(False,False))
                switch(device.url,1,True,NETWORK); self.assertEqual(device.state,[False,True])
                with self.assertRaises(SwitchError): switch(self.device(kind).url,1,True,NETWORK)

    def test_nothing_is_sent_when_already_switched(self):
        device = self.device('shelly2',(True,))
        self.assertTrue(switch(device.url,0,True,NETWORK))
        self.assertFalse([call for call in device.calls if 'Set' in call])

    def test_problems_are_reported(self):
        for device in (self.device('locked'),self.device('other'),self.device('shelly2',stuck=True)):
            with self.subTest(kind=device.kind), self.assertRaises(SwitchError): switch(device.url,0,True,NETWORK)
        for url in ('http://192.168.1.5/','https://127.0.0.1/','http://localhost/','http://[::1]/'):
            with self.subTest(url=url), self.assertRaises(SwitchError) as refused: switch(url,0,True,NETWORK)
            self.assertEqual(refused.exception.status,400)

    def test_api_needs_login_and_release(self):
        device = self.device('shelly2')
        with tempfile.TemporaryDirectory() as folder:
            store, auth, discovery = Collection(Path(folder) / 'collection.json'), Auth(Path(folder) / 'login.json'), Discovery('192.168.50.0/30',[80])
            discovery.network = NETWORK
            store.apply({'upsert':[{'id':'a','name':'Flur','url':device.url,'output':1},{'id':'b','name':'Router','url':device.url + '#b'},{'id':'c','name':'Falsch','url':device.url + '#c','output':True}]})
            server = DashboardServer(('127.0.0.1',0),discovery,store,auth)
            threading.Thread(target=server.serve_forever,args=(.02,),daemon=True).start()
            self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
            page = {'X-Homelab-Request':'1','Host':'192.168.50.10','Origin':'http://192.168.50.10'}
            def call(body, extra=None):
                connection = http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                connection.request('POST','/api/switch',json.dumps(body),{**page,**(extra or {})})
                response = connection.getresponse(); data = json.loads(response.read()); connection.close()
                return response.status, data
            self.assertEqual(call({'id':'a','on':True})[0],403)  # Login is off.
            cookie = auth.handle('set-password',{'password':'nur-ein-test'},page)[1].split(';')[0]
            auth.handle('settings',{'enabled':True},{**page,'Cookie':cookie})
            self.assertEqual(call({'id':'a','on':True})[0],401)
            own = {'Cookie':cookie}
            self.assertEqual([call({'id':i,'on':True},own)[0] for i in ('b','c','gibt-es-nicht')],[403]*3)
            self.assertEqual(call({'id':'a','on':'ja'},own)[0],400)
            self.assertEqual(device.calls,[])
            self.assertEqual(call({'id':'a','on':True},own),(200,{'before':False,'on':True}))
            self.assertEqual(device.state,[True])
            # A page from before this feature must not withdraw the release.
            self.assertEqual(store.apply({'upsert':[{'id':'a','name':'Flur','url':device.url}]})['links'][0]['output'],1)


if __name__ == '__main__':
    unittest.main()
