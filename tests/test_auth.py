"""Checks for the optional passkey login."""
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import auth
from auth import Auth, AuthError, b64encode, verify_es256, verify_rs256
from server import Collection, DashboardServer, Discovery

ORIGIN = 'https://lab.example.com'


def cbor(value):
    def head(kind, number):
        if number < 24: return bytes([kind << 5 | number])
        if number < 256: return bytes([kind << 5 | 24, number])
        return bytes([kind << 5 | 25]) + number.to_bytes(2,'big')
    if isinstance(value, int): return head(0, value) if value >= 0 else head(1, -1 - value)
    if isinstance(value, bytes): return head(2, len(value)) + value
    if isinstance(value, str): return head(3, len(value.encode())) + value.encode()
    return head(5, len(value)) + b''.join(cbor(k) + cbor(v) for k, v in value.items())


class Device:
    """A software passkey for the tests only."""
    def __init__(self, secret=123456789, identity=b'device-credential-1', origin=ORIGIN):
        self.secret, self.identity, self.origin, self.counter = secret, identity, origin, 0
        self.x, self.y = auth.point_multiply(secret, auth.G)

    def client(self, kind, challenge, origin=None):
        return json.dumps({'type':kind,'challenge':challenge,'origin':origin or self.origin}).encode()

    def authenticator(self, flags, extra=b'', rp='lab.example.com'):
        self.counter += 1
        return hashlib.sha256(rp.encode()).digest() + bytes([flags]) + self.counter.to_bytes(4,'big') + extra

    def register(self, challenge, flags=0x45):
        key = cbor({1:2, 3:-7, -1:1, -2:self.x.to_bytes(32,'big'), -3:self.y.to_bytes(32,'big')})
        data = self.authenticator(flags, bytes(16) + len(self.identity).to_bytes(2,'big') + self.identity + key)
        return {'clientDataJSON':b64encode(self.client('webauthn.create', challenge)),'attestationObject':b64encode(cbor({'fmt':'none','attStmt':{},'authData':data})),'name':'Testgerät'}

    def login(self, challenge, flags=5, origin=None, rp='lab.example.com', kind='webauthn.get'):
        client = self.client(kind, challenge, origin)
        data = self.authenticator(flags, rp=rp)
        digest = int.from_bytes(hashlib.sha256(data + hashlib.sha256(client).digest()).digest(),'big')
        nonce = 987654321 + self.counter
        r = auth.point_multiply(nonce, auth.G)[0] % auth.N
        s = pow(nonce, -1, auth.N) * (digest + r * self.secret) % auth.N
        def integer(value):
            raw = value.to_bytes(value.bit_length() // 8 + 1,'big')
            return bytes([2, len(raw)]) + raw
        body = integer(r) + integer(s)
        return {'id':b64encode(self.identity),'clientDataJSON':b64encode(client),'authenticatorData':b64encode(data),'signature':b64encode(bytes([0x30, len(body)]) + body)}


def headers(cookie=None, origin=ORIGIN, **extra):
    result = {'Origin':origin,'Host':origin.split('//')[1],**extra}
    if cookie: result['Cookie'] = cookie.split(';')[0]
    return result


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'login.json'
        self.auth = Auth(self.path)
        self.device = Device()

    def setup_login(self):
        challenge = self.auth.handle('register-options',{},headers())[0]['challenge']
        cookie = self.auth.handle('register',self.device.register(challenge),headers())[1]
        self.auth.handle('settings',{'enabled':True},headers(cookie))
        return cookie

    def challenge(self):
        return self.auth.handle('login-options',{},headers())[0]['challenge']

    def refused(self, action, body, sent=None):
        with self.assertRaises(AuthError):
            self.auth.handle(action, body, sent or headers())

    def test_published_ecdsa_vector(self):
        # RFC 6979, A.2.5: P-256, SHA-256, message "sample".
        x = 0x60FED4BA255A9D31C961EB74C6356D68C049B8923B61FA6CE669622E60F29FB6
        y = 0x7903FE1008B8BC99A41AE9E95628BC64F2F1B20C2D7E9F5177A3C294D4462299
        r = 'EFD48B2AACB6A8FD1140DD9CD45E81D69D2C877B56AAF991C34D0EA84EAF3716'
        s = 'F7CB1C942D657C41D436C7A1B6E29F65F3E900DBB9AFF4064DC4AB2F843ACDA8'
        signature = bytes.fromhex('3046022100' + r + '022100' + s)
        self.assertTrue(verify_es256(x, y, b'sample', signature))
        self.assertFalse(verify_es256(x, y, b'Sample', signature))
        self.assertFalse(verify_es256(x, y + 1, b'sample', signature))
        for broken in [b'', signature[:-1], signature + b'\0', bytes.fromhex('3006020100020100'), bytes.fromhex('3006020101020100')]:
            with self.subTest(broken=broken.hex()[:20]):
                try: self.assertFalse(verify_es256(x, y, b'sample', broken))
                except ValueError: pass

    def test_open_by_default(self):
        self.assertTrue(self.auth.allowed({}))
        self.refused('settings',{'enabled':True})  # Never lock without a passkey.

    def test_login_lock_and_logout(self):
        cookie = self.setup_login()
        self.assertTrue(self.auth.allowed(headers(cookie)))
        self.assertFalse(self.auth.allowed(headers()))
        self.assertFalse(self.auth.allowed({'Cookie':'homelab_session=' + 'x' * 43}))
        for part in ('HttpOnly','SameSite=Strict','Secure'): self.assertIn(part, cookie)
        self.assertNotIn(cookie.split('=')[1].split(';')[0], self.path.read_text())
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.auth.handle('logout',{},headers(cookie))
        self.assertFalse(self.auth.allowed(headers(cookie)))
        again = self.auth.handle('login',self.device.login(self.challenge()),headers())[1]
        self.assertTrue(self.auth.allowed(headers(again)))
        self.assertTrue(Auth(self.path).allowed(headers(again)))  # Survives a restart.
        self.auth.handle('settings',{'enabled':False},headers(again))
        self.assertTrue(self.auth.allowed({}))

    def test_forged_logins_are_refused(self):
        self.setup_login()
        self.refused('login', self.device.login('unbekannt'))
        self.refused('login', self.device.login(self.challenge(), origin='https://evil.example'))
        self.refused('login', self.device.login(self.challenge(), rp='evil.example'))
        self.refused('login', self.device.login(self.challenge(), flags=1))  # Without PIN or finger.
        self.refused('login', self.device.login(self.challenge(), kind='webauthn.create'))
        stranger = Device(secret=42); stranger.counter = 50
        self.refused('login', stranger.login(self.challenge()))
        self.refused('login', Device(secret=42, identity=b'other').login(self.challenge()))
        used = self.device.login(self.challenge())
        self.auth.handle('login', used, headers())
        self.refused('login', used)  # Replay.
        self.device.counter = 0
        self.refused('login', self.device.login(self.challenge()))  # Cloned key.
        self.refused('login', {'id':1})

    def test_login_belongs_to_one_address(self):
        cookie = self.setup_login()
        self.refused('login-options',{},headers(origin='http://192.168.50.10'))
        self.refused('login-options',{},{'Origin':'https://evil.example','Host':'lab.example.com'})
        self.refused('register-options',{},headers())  # Others cannot add their own passkey.
        self.refused('settings',{'enabled':False},headers())
        self.auth.handle('settings',{'enabled':False},headers(cookie))
        self.refused('settings',{'enabled':True},headers())  # Nor change it while it is off.
        self.refused('register-options',{},headers())

    def test_needs_https_with_a_name(self):
        for origin in ('http://192.168.50.10','https://192.168.50.10','http://lab.example.com'):
            with self.subTest(origin=origin): self.refused('register-options',{},headers(origin=origin))
        self.auth.handle('register-options',{},headers(origin='http://localhost:8799'))

    def test_idle_lock_ignores_polling(self):
        cookie = self.setup_login()
        self.auth.handle('settings',{'idle':5},headers(cookie))
        session = next(iter(self.auth.data['sessions'].values()))
        session['active'] = time.time() - 200
        self.assertTrue(self.auth.allowed(headers(cookie)))
        self.assertLess(session['active'], time.time() - 190)
        self.assertTrue(self.auth.allowed(headers(cookie, **{'X-Homelab-Active':'1'})))
        self.assertGreater(session['active'], time.time() - 5)
        session['active'] = time.time() - 400
        self.assertFalse(self.auth.allowed(headers(cookie, **{'X-Homelab-Active':'1'})))

    def test_last_passkey_and_removed_devices(self):
        cookie = self.setup_login()
        second = Device(secret=77, identity=b'device-credential-2')
        self.auth.handle('register',second.register(self.auth.handle('register-options',{},headers(cookie))[0]['challenge']),headers(cookie))
        other = self.auth.handle('login',second.login(self.challenge()),headers())[1]
        self.auth.handle('remove',{'id':b64encode(second.identity)},headers(cookie))
        self.assertFalse(self.auth.allowed(headers(other)))
        self.refused('remove',{'id':b64encode(self.device.identity)},headers(cookie))
        self.assertTrue(self.auth.data['enabled'])

    def test_unreadable_file_stays_locked_and_reset_opens(self):
        self.setup_login()
        self.path.write_text('{kaputt')
        with self.assertRaises(AuthError): self.auth.allowed({})
        with self.assertRaises(SystemExit): Auth(self.path)
        self.assertTrue(auth.reset(self.path))
        self.assertTrue(self.auth.allowed({}))  # The running server notices the reset.

    def test_password_without_https(self):
        page = headers(origin='http://192.168.50.10')
        self.refused('set-password',{'password':'kurz'},page)
        cookie = self.auth.handle('set-password',{'password':'nur-ein-test'},page)[1]
        self.assertNotIn('Secure',cookie); self.assertIn('HttpOnly',cookie)
        self.assertNotIn('nur-ein-test',self.path.read_text())
        own = headers(cookie,origin='http://192.168.50.10')
        self.refused('settings',{'enabled':True},page)  # Others cannot use the switch.
        self.refused('set-password',{'password':'fremdes-passwort'},page)
        self.auth.handle('settings',{'enabled':True},own)
        self.assertFalse(self.auth.allowed(page)); self.assertTrue(self.auth.allowed(own))
        self.refused('remove-password',{},own)  # Would lock everyone out.
        second = self.auth.handle('password-login',{'password':'nur-ein-test'},page)[1]
        self.assertTrue(Auth(self.path).allowed(headers(second)))
        new = self.auth.handle('set-password',{'password':'anderes-passwort'},own)[1]
        self.assertFalse(self.auth.allowed(headers(second)))
        self.assertTrue(self.auth.allowed(headers(new)))
        self.refused('password-login',{'password':'nur-ein-test'},page)
        self.refused('password-login',{'password':'anderes-passwort'},{'Origin':'http://evil.example','Host':'192.168.50.10'})

    def test_http_and_https_side_by_side(self):
        plain, encrypted = headers(origin='http://192.168.50.10'), headers(origin='https://192.168.50.10')
        first = self.auth.handle('set-password',{'password':'nur-ein-test'},plain)[1].split(';')[0]
        self.auth.handle('settings',{'enabled':True},{**plain,'Cookie':first})
        second = self.auth.handle('password-login',{'password':'nur-ein-test'},encrypted)[1]
        self.assertIn('Secure',second); second = second.split(';')[0]
        # Browsers refuse to overwrite a Secure cookie over HTTP; the same name would lock out the HTTP address.
        self.assertNotEqual(first.split('=')[0],second.split('=')[0])
        stale = 'homelab_session=' + 'x' * 43
        self.assertTrue(self.auth.allowed({**encrypted,'Cookie':stale + '; ' + second}))
        self.auth.handle('logout',{},{**encrypted,'Cookie':first + '; ' + second})
        for cookie in (first, second): self.assertFalse(self.auth.allowed({**encrypted,'Cookie':cookie}))

    def test_password_guessing_is_limited(self):
        page = headers(origin='http://192.168.50.10')
        self.auth.handle('set-password',{'password':'nur-ein-test'},page)
        with patch('auth.hash_password',side_effect=lambda value, salt: value.encode()), patch.dict(self.auth.data['password'],{'hash':b64encode(b'richtig!')}):
            for _ in range(5):
                with self.assertRaises(AuthError) as wrong: self.auth.handle('password-login',{'password':'falsch'},page,'192.168.50.7')
                self.assertEqual(wrong.exception.status,403)
            with self.assertRaises(AuthError) as blocked: self.auth.handle('password-login',{'password':'richtig!'},page,'192.168.50.7')
            self.assertEqual(blocked.exception.status,429)
            self.auth.handle('password-login',{'password':'richtig!'},page,'192.168.50.8')  # Other devices still work.
            for number in range(45):
                with self.assertRaises(AuthError): self.auth.handle('password-login',{'password':'falsch'},page,f'10.0.0.{number}')
            with self.assertRaises(AuthError) as full: self.auth.handle('password-login',{'password':'richtig!'},page,'192.168.50.8')
            self.assertEqual(full.exception.status,429)
            self.auth.failures = [(when - 1000, client) for when, client in self.auth.failures]
            self.auth.handle('password-login',{'password':'richtig!'},page,'192.168.50.7')

    def test_password_and_passkey_together(self):
        cookie = self.setup_login()
        self.refused('password-login',{'password':'gibt-es-nicht'})
        self.auth.handle('set-password',{'password':'nur-ein-test'},headers(cookie))
        self.auth.handle('remove',{'id':b64encode(self.device.identity)},headers(cookie))
        self.assertTrue(self.auth.data['enabled'])
        self.assertFalse(self.auth.allowed(headers(cookie)))
        self.assertTrue(self.auth.allowed(headers(self.auth.handle('password-login',{'password':'nur-ein-test'},headers())[1])))

    def test_every_data_route_is_locked(self):
        cookie = self.setup_login()
        server = DashboardServer(('127.0.0.1',0), Discovery('192.168.50.0/30',[80]), Collection(Path(self.folder.name) / 'collection.json'), self.auth)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        def call(method, path, sent):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
            connection.request(method, path, '{}' if method == 'POST' else None, sent)
            response = connection.getresponse(); body = response.read(); connection.close()
            return response.status, body
        own = {'X-Homelab-Request':'1'}
        for method, path in [('GET','/api/discovery'),('GET','/api/collection'),('GET','/api/config'),('GET','/api/log'),('POST','/api/switch'),('GET','/discovered.json'),('GET','/api/discovery?x=1'),('POST','/api/collection'),('POST','/api/scan')]:
            with self.subTest(path=path): self.assertEqual(call(method, path, own)[0],401)
        self.assertEqual(call('GET','/api/collection',{'Cookie':cookie.split(';')[0]})[0],200)
        self.assertEqual(call('GET','/api/health',{})[0],200)
        self.assertEqual(call('POST','/api/auth/login-options',{})[0],403)
        self.assertEqual(call('POST','/api/auth/handle',own)[0],404)
        status, body = call('GET','/api/auth',{})
        self.assertEqual((status, set(json.loads(body))),(200,{'enabled','allowed','origin','password'}))


if __name__ == '__main__':
    unittest.main()
