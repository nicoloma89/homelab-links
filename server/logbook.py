"""Network logbook: compares two scans and records what changed."""

MISSES = 2  # A single lost answer is not an outage.
MANY = 5  # So many devices at once share one cause, for example a router.
LIMIT = 200


def short(hostname):
    return (hostname or "").split(".")[0].lower()


def _same(one, two):
    return bool(one.get("title")) and (one["title"], one.get("name")) == (two.get("title"), two.get("name"))


def _moved_from(service, missing, online):
    """The one missing service that now answers as `service`, and whether that is only a guess."""
    host = short(service["hostname"])
    certain = [s for s in missing if s["ip"] != service["ip"] and host and short(s["hostname"]) == host and s["port"] == service["port"]]
    if not certain:
        certain = [s for s in missing if s["ip"] == service["ip"] and _same(s, service)]
    if certain:
        return (certain[0], False) if len(certain) == 1 else (None, False)
    # Two devices with the same page cannot be told apart, so only a unique one counts.
    likely = [s for s in missing if _same(s, service)]
    unique = len(likely) == 1 and sum(_same(s, service) for s in online) == 1
    return (likely[0], True) if unique else (None, False)


def _by_device(services):
    devices = {}
    for service in services:
        devices.setdefault(service["ip"], []).append(service)
    return devices


def _entry(kind, at, services, **details):
    first = services[0]
    listed = [{"name": s["name"], "url": s["url"]} for s in services[:20]]
    return {"at": at, "type": kind, "ip": first["ip"], "host": first["hostname"], "services": listed, "count": len(services), **details}


def _grouped(kind, at, services, whole):
    """One entry per device, or a single one when many whole devices change together."""
    devices = _by_device(services)
    since = lambda items: max(s["lastSeen"] for s in items)
    together = {ip: items for ip, items in devices.items() if whole(ip)}
    entries = []
    if len(together) >= MANY:
        names = [short(items[0]["hostname"]) or items[0]["name"] for items in together.values()]
        entries.append({"at": at, "type": kind, "devices": names[:20], "count": len(names), "since": max(map(since, together.values()))})
    else:
        together = {}
    return entries + [_entry(kind, at, items, whole=whole(ip), since=since(items)) for ip, items in devices.items() if ip not in together]


def compare(old, current, at):
    """Return new log entries. Marks missing services in `current` with "missed" and "gone"."""
    online = [s for s in current.values() if s["online"]]
    missing = [s for s in current.values() if not s["online"]]
    for service in missing:
        before = old[service["id"]]
        # Services missing since before the logbook existed are old news.
        service["gone"] = before.get("gone", not before.get("online") and "missed" not in before)
        service["missed"] = before.get("missed", 0) + bool(online)  # An empty scan means that this server is offline.
    if not old or not online:
        return []
    entries = []

    fresh, moves = [], {}
    for service in online:
        if service["id"] in old:
            continue
        source, guess = _moved_from(service, missing, online)
        if source and source["id"] not in {s["id"] for pairs in moves.values() for s, _ in pairs}:
            moves.setdefault((source["ip"], service["ip"], guess), []).append((source, service))
        else:
            fresh.append(service)
    for (_, _, guess), pairs in moves.items():
        for source, _ in pairs:
            source["gone"] = True  # Explained by the move, so no outage follows.
        entries.append(_entry("moved", at, [target for _, target in pairs], **{"from": pairs[0][0]["url"], "to": pairs[0][1]["url"], "guess": guess}))
    known = {s["ip"] for s in old.values()}
    entries += [_entry("new", at, items, whole=ip not in known) for ip, items in _by_device(fresh).items()]

    renamed = {}
    for service in online:
        before = short(old.get(service["id"], {}).get("hostname"))
        if before and short(service["hostname"]) not in ("", before):
            renamed.setdefault(service["ip"], (before, service))
    entries += [_entry("renamed", at, [service], **{"from": before, "to": short(service["hostname"])}) for before, service in renamed.values()]

    back = [{**s, "lastSeen": old[s["id"]]["lastSeen"]} for s in online if old.get(s["id"], {}).get("gone")]
    answered = {s["ip"] for s in old.values() if s.get("online")}
    entries += _grouped("back", at, back, lambda ip: ip not in answered)

    up = {s["ip"] for s in online}
    lost = {s["ip"] for s in missing if s["missed"] >= MISSES}
    # A device that is completely gone is reported once with everything on it.
    gone = [s for s in missing if not s["gone"] and (s["missed"] >= MISSES or (s["ip"] in lost and s["ip"] not in up))]
    for service in gone:
        service["gone"] = True
    return entries + _grouped("gone", at, gone, lambda ip: ip not in up)
