"""Switches Shelly, WLED and Tasmota devices directly in the LAN."""

import http.client
import ipaddress
import json
import time
from urllib.parse import urlsplit

TIMEOUT = 2
DEADLINE = 8  # Stays below the 10 seconds nginx waits.

# Path that reads the state, key of the state, path and body that change it.
# Reading changes nothing, so the first path that answers tells the kind of device.
DIALECTS = [
    ("/rpc/Switch.GetStatus?id={channel}", "output", "/rpc/Switch.Set?id={channel}&on={on}", None),
    ("/rpc/Light.GetStatus?id={channel}", "output", "/rpc/Light.Set?id={channel}&on={on}", None),
    ("/relay/{channel}", "ison", "/relay/{channel}?turn={turn}", None),
    ("/light/{channel}", "ison", "/light/{channel}?turn={turn}", None),
    ("/json/state", "on", "/json/state", '{{"on":{on}}}'),
    ("/cm?cmnd=Power{number}", "POWER", "/cm?cmnd=Power{number}%20{turn}", None),
]


class SwitchError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def _request(host, port, path, body, deadline):
    """JSON answer of the device, or None if it does not know this path. Follows no redirects."""
    timeout = min(TIMEOUT, deadline - time.monotonic())
    if timeout <= 0:
        raise SwitchError("Das Gerät antwortet zu langsam.")
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        connection.request("POST" if body else "GET", path, body, {"Content-Type": "application/json"} if body else {})
        response = connection.getresponse()
        if response.status == 401:
            raise SwitchError("Das Gerät verlangt ein eigenes Passwort und lässt sich so nicht schalten.")
        data = json.loads(response.read(65536)) if response.status == 200 else None
        return data if isinstance(data, dict) else None
    except (OSError, http.client.HTTPException) as error:
        raise SwitchError("Das Gerät antwortet nicht.") from error
    except ValueError:
        return None
    finally:
        connection.close()


def _state(data, key, channel):
    """True, False or None if the answer holds no switch state."""
    value = (data or {}).get(key)
    if key == "POWER":  # Tasmota numbers the outputs only if there are several.
        value = {"ON": True, "OFF": False}.get((data or {}).get(f"POWER{channel + 1}", value if channel == 0 else None))
    return value if isinstance(value, bool) else None


def switch(url, channel, on, network):
    """Switch one output and return its state before. Only devices in the scanned network are reached."""
    parsed = urlsplit(url)
    try:
        inside = parsed.scheme == "http" and ipaddress.ip_address(parsed.hostname) in network
    except ValueError:
        inside = False
    if not inside:
        raise SwitchError("Schalten geht nur mit einer http-Adresse und IP aus dem Suchnetz.", 400)
    host, port = parsed.hostname, parsed.port or 80
    deadline = time.monotonic() + DEADLINE
    values = {"channel": channel, "number": channel + 1, "on": "true" if on else "false", "turn": "on" if on else "off"}
    for read, key, write, body in DIALECTS:
        before = _state(_request(host, port, read.format(**values), None, deadline), key, channel)
        if before is None:
            continue
        if before != on:
            _request(host, port, write.format(**values), body and body.format(**values), deadline)
            if _state(_request(host, port, read.format(**values), None, deadline), key, channel) != on:
                raise SwitchError("Das Gerät hat nicht geschaltet.")
        return before
    raise SwitchError("Dieser Ausgang wurde nicht gefunden. Unterstützt werden Shelly, WLED und Tasmota.")
