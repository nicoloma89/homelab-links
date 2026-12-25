"""Optional login for the dashboard: passkeys (WebAuthn), or a password where HTTPS is missing.

Only public data is processed here: private keys never leave the user's device.
"""
import base64
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import secrets
import threading
import time
from urllib.parse import urlsplit

LOG = logging.getLogger("homelab.auth")
COOKIE = "homelab_session"
# Browsers refuse to replace a Secure cookie over HTTP, so both addresses need their own name.
SECURE_COOKIE = "__Host-homelab_session"
CHALLENGE_SECONDS = 300
SESSION_SECONDS = 30 * 24 * 60 * 60
PASSWORD_LENGTH = (8, 200)
PASSWORD_SESSION = "password"  # Takes the place of the passkey id in a session.
ATTEMPT_SECONDS = 15 * 60
ATTEMPTS_PER_CLIENT, ATTEMPTS_TOTAL = 5, 50
IDLE_CHOICES = (0, 5, 15, 60, 480)  # Minutes, 0 = never.


class AuthError(Exception):
    def __init__(self, message, status=403):
        super().__init__(message)
        self.status = status


def b64encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64decode(value):
    if not isinstance(value, str) or len(value) > 20000:
        raise ValueError("Invalid base64url")
    return base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)


def read_cbor(data, offset=0, depth=0):
    """Minimal CBOR reader for the definite-length types WebAuthn uses."""
    if depth > 8 or offset >= len(data):
        raise ValueError("Invalid CBOR")
    kind, info = data[offset] >> 5, data[offset] & 31
    offset += 1
    if info < 24:
        value = info
    elif info < 28:
        size = 1 << (info - 24)
        if offset + size > len(data):
            raise ValueError("Invalid CBOR")
        value = int.from_bytes(data[offset:offset + size], "big")
        offset += size
    else:
        raise ValueError("Unsupported CBOR")
    if kind == 0:
        return value, offset
    if kind == 1:
        return -1 - value, offset
    if kind in (2, 3):
        if offset + value > len(data):
            raise ValueError("Invalid CBOR")
        chunk = data[offset:offset + value]
        return (chunk if kind == 2 else chunk.decode("utf-8")), offset + value
    if kind in (4, 5):
        if value > 100:
            raise ValueError("Invalid CBOR")
        items = []
        for _ in range(value * (kind - 3)):
            item, offset = read_cbor(data, offset, depth + 1)
            items.append(item)
        return (items if kind == 4 else dict(zip(items[::2], items[1::2]))), offset
    if kind == 7 and info in (20, 21, 22):
        return {20: False, 21: True, 22: None}[info], offset
    raise ValueError("Unsupported CBOR")


# ---- Signature checks. Verification handles public values only, so timing is no concern.
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def on_curve(x, y):
    return 0 <= x < P and 0 <= y < P and (y * y - (x * x * x - 3 * x + B)) % P == 0


def point_add(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a[0] == b[0]:
        if (a[1] + b[1]) % P == 0:
            return None
        slope = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, P) % P
    else:
        slope = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (slope * slope - a[0] - b[0]) % P
    return x, (slope * (a[0] - x) - a[1]) % P


def point_multiply(factor, point):
    result = None
    while factor:
        if factor & 1:
            result = point_add(result, point)
        point = point_add(point, point)
        factor >>= 1
    return result


def read_der_signature(signature):
    """Strict DER: SEQUENCE of two positive, minimally encoded integers."""
    if len(signature) < 8 or signature[0] != 0x30 or signature[1] != len(signature) - 2 or signature[1] > 127:
        raise ValueError("Invalid signature")
    offset, numbers = 2, []
    for _ in range(2):
        if offset + 2 > len(signature) or signature[offset] != 2:
            raise ValueError("Invalid signature")
        size = signature[offset + 1]
        raw = signature[offset + 2:offset + 2 + size]
        if not size or len(raw) != size or raw[0] & 0x80 or (size > 1 and raw[0] == 0 and not raw[1] & 0x80):
            raise ValueError("Invalid signature")
        numbers.append(int.from_bytes(raw, "big"))
        offset += 2 + size
    if offset != len(signature):
        raise ValueError("Invalid signature")
    return numbers


def verify_es256(x, y, message, signature):
    r, s = read_der_signature(signature)
    if not (0 < r < N and 0 < s < N) or not on_curve(x, y):
        return False
    digest = int.from_bytes(hashlib.sha256(message).digest(), "big")
    inverse = pow(s, -1, N)
    point = point_add(point_multiply(digest * inverse % N, G), point_multiply(r * inverse % N, (x, y)))
    return point is not None and point[0] % N == r


def verify_rs256(modulus, exponent, message, signature):
    size = (modulus.bit_length() + 7) // 8
    value = int.from_bytes(signature, "big")
    if len(signature) != size or value >= modulus:
        return False
    prefix = bytes.fromhex("3031300d060960864801650304020105000420")
    tail = prefix + hashlib.sha256(message).digest()
    expected = b"\x00\x01" + b"\xff" * (size - len(tail) - 3) + b"\x00" + tail
    return hmac.compare_digest(pow(value, exponent, modulus).to_bytes(size, "big"), expected)


def read_public_key(cose):
    """Convert a COSE key to JSON-friendly values and reject anything unexpected."""
    if cose.get(1) == 2 and cose.get(3) == -7 and cose.get(-1) == 1:
        if len(cose[-2]) != 32 or len(cose[-3]) != 32:
            raise ValueError("Invalid key")
        x, y = int.from_bytes(cose[-2], "big"), int.from_bytes(cose[-3], "big")
        if not on_curve(x, y):
            raise ValueError("Invalid key")
        return {"alg": -7, "x": format(x, "064x"), "y": format(y, "064x")}
    if cose.get(1) == 3 and cose.get(3) == -257:
        n, e = int.from_bytes(cose[-1], "big"), int.from_bytes(cose[-2], "big")
        if not 2048 <= n.bit_length() <= 4096 or e < 3 or e.bit_length() > 32 or not e & 1:
            raise ValueError("Invalid key")
        return {"alg": -257, "n": format(n, "x"), "e": e}
    raise ValueError("Unsupported key")


def verify_signature(key, message, signature):
    if key["alg"] == -7:
        return verify_es256(int(key["x"], 16), int(key["y"], 16), message, signature)
    if key["alg"] == -257:
        return verify_rs256(int(key["n"], 16), key["e"], message, signature)
    return False


def hash_password(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 15, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32)


def request_origin(headers):
    """The page's own origin, taken from the browser and checked against the requested host."""
    origin = urlsplit(headers.get("Origin") or "")
    host = headers.get("Host") or ""
    if not origin.scheme or not origin.hostname or origin.netloc.lower() != host.lower():
        raise AuthError("Anfrage nicht erlaubt.")
    return f"{origin.scheme}://{origin.netloc.lower()}", origin.hostname.lower()


class Auth:
    """Settings, passkeys and sessions. Without an enabled login everything stays open."""

    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.RLock()
        self.challenges = {}
        self.failures = []  # (time, client) of wrong passwords
        self.stamp = None
        self.data = {}
        self._read()

    # ---- storage
    def _read(self):
        """Load the file, and again whenever the reset command has changed it."""
        try:
            info = self.path.stat()
        except FileNotFoundError:
            self.stamp = None
            self.data = {"enabled": False, "idle": 15, "origin": None, "rpId": None, "user": b64encode(secrets.token_bytes(16)), "passkeys": [], "sessions": {}}
            return
        stamp = (info.st_mtime_ns, info.st_ino)
        if stamp == self.stamp:
            return
        try:
            data = json.loads(self.path.read_text())
            if not isinstance(data["enabled"], bool) or not isinstance(data["passkeys"], list) or not isinstance(data["sessions"], dict):
                raise ValueError("Invalid login file")
        except (OSError, ValueError, KeyError, TypeError) as error:
            # Never fall back to an open dashboard when the login file is unreadable.
            raise SystemExit(f"Die Login-Datei {self.path} ist nicht lesbar. Zurücksetzen mit: python3 server.py --reset-login") from error
        self.data, self.stamp = data, stamp

    def _refresh(self):
        try:
            self._read()
        except SystemExit as error:
            LOG.error("%s", error)
            raise AuthError("Die Login-Daten sind nicht lesbar.", 500) from None

    def _write(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as handle:
            json.dump(self.data, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(self.path)
        info = self.path.stat()
        self.stamp = (info.st_mtime_ns, info.st_ino)

    # ---- sessions
    @staticmethod
    def _tokens(headers):
        """Over HTTPS the browser also sends the cookie of the HTTP address."""
        cookies = [part.strip().partition("=") for part in (headers.get("Cookie") or "").split(";")]
        return [hashlib.sha256(value.encode()).hexdigest() for name, _, value in cookies if name in (COOKIE, SECURE_COOKIE) and 20 <= len(value) <= 100]

    def _session(self, headers):
        for token in self._tokens(headers):
            session = self._check_session(token)
            if session:
                return token, session
        return None, None

    def _check_session(self, token):
        session = self.data["sessions"].get(token)
        if not session:
            return None
        current = time.time()
        idle = self.data["idle"] * 60
        if current - session["created"] > SESSION_SECONDS or (idle and current - session["active"] > idle) or not self._still_valid(session["passkey"]):
            del self.data["sessions"][token]
            self._write()
            return None
        return session

    def _still_valid(self, method):
        if method == PASSWORD_SESSION:
            return bool(self.data.get("password"))
        return any(key["id"] == method for key in self.data["passkeys"])

    @property
    def enabled(self):
        with self.lock:
            self._refresh()
            return self.data["enabled"]

    def allowed(self, headers):
        """True when this request may see or change anything."""
        with self.lock:
            self._refresh()
            if not self.data["enabled"]:
                return True
            _, session = self._session(headers)
            if not session:
                return False
            # Only real interaction prolongs the session, not the page's own polling.
            if headers.get("X-Homelab-Active") == "1" and time.time() - session["active"] > 20:
                session["active"] = time.time()
                self._write()
            return True

    def _start_session(self, passkey, origin):
        token = secrets.token_urlsafe(32)
        current = time.time()
        sessions = self.data["sessions"]
        for old in [key for key, value in sessions.items() if current - value["created"] > SESSION_SECONDS]:
            del sessions[old]
        for old in sorted(sessions, key=lambda key: sessions[key]["active"])[:-49]:
            del sessions[old]
        sessions[hashlib.sha256(token.encode()).hexdigest()] = {"passkey": passkey, "created": current, "active": current}
        name, secure = (SECURE_COOKIE, "; Secure") if origin.startswith("https://") else (COOKIE, "")
        return f"{name}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_SECONDS}{secure}"

    # ---- WebAuthn
    def _challenge(self, purpose, origin):
        current = time.time()
        self.challenges = {key: value for key, value in self.challenges.items() if value[2] > current}
        while len(self.challenges) >= 200:
            self.challenges.pop(next(iter(self.challenges)))
        challenge = b64encode(secrets.token_bytes(32))
        self.challenges[challenge] = (purpose, origin, current + CHALLENGE_SECONDS)
        return challenge

    def _client_data(self, encoded, kind, purpose, origin):
        raw = b64decode(encoded)
        client = json.loads(raw)
        known = self.challenges.pop(client.get("challenge"), None)  # Each challenge works once.
        if not known or known[0] != purpose or known[1] != origin or known[2] < time.time():
            raise AuthError("Die Anmeldung ist abgelaufen. Bitte noch einmal versuchen.")
        if client.get("type") != kind or client.get("origin") != origin or client.get("crossOrigin") is True:
            raise AuthError("Der Passkey gehört zu einer anderen Adresse.")
        return hashlib.sha256(raw).digest()

    @staticmethod
    def _authenticator(data, rp_id):
        if len(data) < 37 or data[:32] != hashlib.sha256(rp_id.encode()).digest():
            raise AuthError("Der Passkey gehört zu einer anderen Adresse.")
        if data[32] & 0b101 != 0b101:  # User present and verified (PIN, finger, face).
            raise AuthError("Bitte den Passkey mit PIN, Finger oder Gesicht bestätigen.")
        return data[32], int.from_bytes(data[33:37], "big")

    def _page(self, headers):
        origin, host = request_origin(headers)
        if self.data["passkeys"] and origin != self.data["origin"]:
            raise AuthError(f"Der Login funktioniert nur über {self.data['origin']}.")
        return origin, host

    def status(self, headers):
        with self.lock:
            allowed = self.allowed(headers)
            result = {"enabled": self.data["enabled"], "allowed": allowed, "origin": self.data["origin"] if self.data["passkeys"] else None, "password": bool(self.data.get("password"))}
            if allowed:
                _, session = self._session(headers)
                result.update(idle=self.data["idle"], signedIn=bool(session), passkeys=[{"id": key["id"], "name": key["name"], "created": key["created"], "current": bool(session) and key["id"] == session["passkey"]} for key in self.data["passkeys"]])
            return result

    def _require_proof(self, headers):
        """Once a passkey or password exists, managing the login needs a session even while it is switched off."""
        if (self.data["passkeys"] or self.data.get("password")) and not self._session(headers)[1]:
            raise AuthError("Bitte zuerst anmelden.", 401)

    def require_proof(self, headers):
        """The server settings are protected like the login itself."""
        with self.lock:
            self._refresh()
            self._require_proof(headers)

    def handle(self, action, body, headers, client=""):
        """Returns (response, cookie). Raises AuthError with a message for the user."""
        with self.lock:
            self._refresh()
            self.client = client
            try:
                return getattr(self, "_do_" + action.replace("-", "_"))(body, headers)
            except AuthError:
                raise
            except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError):
                raise AuthError("Der Passkey konnte nicht geprüft werden.", 400) from None

    ACTIONS = ("register-options", "register", "login-options", "login", "logout", "settings", "remove", "password-login", "set-password", "remove-password")

    def _do_register_options(self, body, headers):
        origin, host = self._page(headers)
        self._require_proof(headers)
        if not (origin.startswith("https://") or host == "localhost") or host.replace(".", "").isdigit() or ":" in host:
            raise AuthError("Passkeys brauchen eine HTTPS-Adresse mit Domainnamen.")
        return {"challenge": self._challenge("register", origin), "rp": {"id": host, "name": "home.lab"},
                "user": {"id": self.data["user"], "name": "home.lab", "displayName": "home.lab"},
                "pubKeyCredParams": [{"type": "public-key", "alg": -7}, {"type": "public-key", "alg": -257}],
                "excludeCredentials": [{"type": "public-key", "id": key["id"]} for key in self.data["passkeys"]],
                "authenticatorSelection": {"residentKey": "preferred", "userVerification": "required"},
                "attestation": "none", "timeout": 120000}, None

    def _do_register(self, body, headers):
        origin, host = self._page(headers)
        self._require_proof(headers)
        self._client_data(body["clientDataJSON"], "webauthn.create", "register", origin)
        attestation, _ = read_cbor(b64decode(body["attestationObject"]))
        auth_data = attestation["authData"]
        flags, counter = self._authenticator(auth_data, host)
        if not flags & 0x40:
            raise ValueError("No credential")
        size = int.from_bytes(auth_data[53:55], "big")
        if not 0 < size <= 1023 or len(auth_data) < 55 + size:
            raise ValueError("Invalid credential")
        identity = b64encode(auth_data[55:55 + size])
        key, _ = read_cbor(auth_data, 55 + size)
        if any(entry["id"] == identity for entry in self.data["passkeys"]):
            raise AuthError("Dieser Passkey ist schon eingerichtet.", 409)
        if len(self.data["passkeys"]) >= 20:
            raise AuthError("Höchstens 20 Passkeys sind möglich.", 409)
        name = str(body.get("name") or "").strip()[:40] or f"Passkey {len(self.data['passkeys']) + 1}"
        self.data["passkeys"].append({"id": identity, "key": read_public_key(key), "counter": counter, "name": name, "created": int(time.time() * 1000)})
        self.data.update(origin=origin, rpId=host)
        cookie = None if self._session(headers)[1] else self._start_session(identity, origin)
        self._write()
        LOG.info("Passkey eingerichtet: %s", name)
        return {"ok": True}, cookie

    def _do_login_options(self, body, headers):
        origin, _ = self._page(headers)
        if not self.data["passkeys"]:
            raise AuthError("Es ist noch kein Passkey eingerichtet.", 409)
        return {"challenge": self._challenge("login", origin), "rpId": self.data["rpId"], "userVerification": "required", "timeout": 120000,
                "allowCredentials": [{"type": "public-key", "id": key["id"]} for key in self.data["passkeys"]]}, None

    def _do_login(self, body, headers):
        origin, _ = self._page(headers)
        client_hash = self._client_data(body["clientDataJSON"], "webauthn.get", "login", origin)
        entry = next((key for key in self.data["passkeys"] if key["id"] == body["id"]), None)
        if not entry:
            raise AuthError("Dieser Passkey ist hier nicht eingerichtet.")
        auth_data = b64decode(body["authenticatorData"])
        _, counter = self._authenticator(auth_data, self.data["rpId"])
        if not verify_signature(entry["key"], auth_data + client_hash, b64decode(body["signature"])):
            LOG.warning("Anmeldung mit ungültiger Signatur abgelehnt")
            raise AuthError("Der Passkey konnte nicht geprüft werden.")
        if (counter or entry["counter"]) and counter <= entry["counter"]:
            LOG.warning("Passkey %s: Zähler nicht gestiegen, möglicherweise kopiert", entry["name"])
            raise AuthError("Dieser Passkey wurde möglicherweise kopiert und ist gesperrt.")
        entry["counter"] = counter
        cookie = self._start_session(entry["id"], origin)
        self._write()
        return {"ok": True}, cookie

    def _check_password(self, value):
        """Slow hash plus a limit on wrong attempts, per device and in total."""
        current = time.time()
        self.failures = [entry for entry in self.failures if entry[0] > current - ATTEMPT_SECONDS]
        own = [entry for entry in self.failures if entry[1] == self.client]
        if len(own) >= ATTEMPTS_PER_CLIENT or len(self.failures) >= ATTEMPTS_TOTAL:
            oldest = (own if len(own) >= ATTEMPTS_PER_CLIENT else self.failures)[0][0]
            minutes = int((oldest + ATTEMPT_SECONDS - current) // 60) + 1
            raise AuthError(f"Zu viele falsche Versuche. Bitte in {minutes} Min. noch einmal versuchen.", 429)
        stored = self.data["password"]
        if not isinstance(value, str) or len(value) > PASSWORD_LENGTH[1] or not hmac.compare_digest(hash_password(value, b64decode(stored["salt"])), b64decode(stored["hash"])):
            self.failures.append((current, self.client))
            LOG.warning("Falsches Passwort von %s", self.client or "unbekannt")
            raise AuthError("Das Passwort stimmt nicht.")
        self.failures = [entry for entry in self.failures if entry[1] != self.client]

    def _do_password_login(self, body, headers):
        origin, _ = request_origin(headers)
        if not self.data.get("password"):
            raise AuthError("Es ist kein Passwort eingerichtet.", 409)
        self._check_password(body["password"])
        cookie = self._start_session(PASSWORD_SESSION, origin)
        self._write()
        return {"ok": True}, cookie

    def _do_set_password(self, body, headers):
        origin, _ = request_origin(headers)
        self._require_proof(headers)
        password = body["password"]
        if not isinstance(password, str) or not PASSWORD_LENGTH[0] <= len(password) <= PASSWORD_LENGTH[1]:
            raise AuthError(f"Das Passwort braucht mindestens {PASSWORD_LENGTH[0]} Zeichen.", 400)
        salt = secrets.token_bytes(16)
        self.data["password"] = {"salt": b64encode(salt), "hash": b64encode(hash_password(password, salt)), "created": int(time.time() * 1000)}
        # A new password signs out every device that used the old one.
        self._drop_sessions(PASSWORD_SESSION)
        cookie = None if self._session(headers)[1] else self._start_session(PASSWORD_SESSION, origin)
        self._write()
        LOG.info("Passwort für den Login festgelegt")
        return {"ok": True}, cookie

    def _do_remove_password(self, body, headers):
        request_origin(headers)
        self._require_proof(headers)
        if self.data["enabled"] and not self.data["passkeys"]:
            raise AuthError("Ohne Passwort kommst du nicht mehr hinein. Schalte zuerst den Login aus.", 409)
        self.data.pop("password", None)
        self._drop_sessions(PASSWORD_SESSION)
        self._write()
        return {"ok": True}, None

    def _drop_sessions(self, method):
        self.data["sessions"] = {token: value for token, value in self.data["sessions"].items() if value["passkey"] != method}

    def _do_logout(self, body, headers):
        # The removed session makes every remaining cookie worthless.
        if [token for token in self._tokens(headers) if self.data["sessions"].pop(token, None)]:
            self._write()
        return {"ok": True}, f"{COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0"

    def _do_settings(self, body, headers):
        request_origin(headers)
        self._require_proof(headers)
        if "enabled" in body:
            if not isinstance(body["enabled"], bool):
                raise ValueError("enabled")
            if body["enabled"] and not self.data["passkeys"] and not self.data.get("password"):
                raise AuthError("Bitte zuerst einen Passkey oder ein Passwort einrichten.", 409)
        if "idle" in body and body["idle"] not in IDLE_CHOICES:
            raise ValueError("idle")
        self.data.update({key: body[key] for key in ("enabled", "idle") if key in body})
        self._write()
        LOG.info("Login %s, Sperre nach %s Minuten", "an" if self.data["enabled"] else "aus", self.data["idle"])
        return {"ok": True}, None

    def _do_remove(self, body, headers):
        request_origin(headers)
        self._require_proof(headers)
        remaining = [key for key in self.data["passkeys"] if key["id"] != body["id"]]
        if not remaining and self.data["enabled"] and not self.data.get("password"):
            raise AuthError("Das ist der letzte Passkey. Schalte zuerst den Login aus.", 409)
        self.data["passkeys"] = remaining
        self._drop_sessions(body["id"])
        if not remaining:
            self.data.update(origin=None, rpId=None)
        self._write()
        return {"ok": True}, None


def reset(path):
    """Emergency exit for a lost passkey; needs shell access to the server."""
    path = Path(path)
    if path.exists():
        path.unlink()
        return True
    return False
