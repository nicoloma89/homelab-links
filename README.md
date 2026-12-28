# home.lab

**English** · [Deutsch](README.de.md)

**A painkiller for everyone who runs more services at home than they can remember IP addresses for.**

If your home network has cameras, smart home devices, a NAS and a few Docker containers, you know the feeling: what was the address of Frigate again? Port 5000 or 8971? home.lab is the one start page that has it all. Type "camera", press Enter, and you are there.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bilder/en/start-night.png">
  <img src="docs/bilder/en/start-day.png" alt="home.lab start page: search field, quick access and services by group">
</picture>

## Which problems does home.lab solve?

| The annoyance | What home.lab does |
| --- | --- |
| You hunt for IP and port in notes, bookmarks or your router. | Every service has a name, a group and tags. The search finds it even if all you remember is "invoice" instead of "Paperless", as long as you added that tag. |
| Maintaining a list of links by hand is tedious, so it goes stale. | home.lab scans your network every few minutes and suggests new web interfaces. One click adds them. |
| A device gets a new IP and the link is dead. | If the service is clearly found at a new address, one click updates the link. |
| Something is down and you only notice when you need it. | The start page shows what changed since your last visit and which favorites are not responding. |
| Your PC has different bookmarks than your phone. | The collection lives on your server and is the same on all devices. |
| To switch a lamp you first have to open the right app. | Type "hall off", press Enter: Shelly, WLED and Tasmota switch directly on the LAN, without a cloud. The login has to be on and the device released for it. So far only tested with simulated devices. |

## What do you get out of it?

- **Less searching:** What you open often moves to the top on its own.
- **Little upkeep:** New services are found for you, you only have to add them.
- **Your data stays with you:** There is no account and no cloud service. home.lab runs on your own server.

home.lab does not replace monitoring tools like Uptime Kuma: the status comes from the last scan and is not a live measurement.

## What it looks like

All pictures show example data.

**Search:** "camera" also finds Frigate, because the service has that tag. New discoveries are listed right below.

![Search for "camera" with two saved matches and one new discovery](docs/bilder/en/search.png)

**Discover:** New web interfaces on the network, added with **+**.

![The Discover view with four new discoveries](docs/bilder/en/discover.png)

| Logbook: what changed on the network | On the phone |
| --- | --- |
| <img src="docs/bilder/en/logbook.png" width="480" alt="Logbook with new, moved and unreachable devices"> | <img src="docs/bilder/en/phone.png" width="260" alt="Start page on a phone"> |

## Good to know

This is a private hobby project for your own home network, not for use on the internet. You need Docker with Compose, or Python 3; no other packages are required. There is a [separate guide for Portainer](docs/PORTAINER.md). The project notes on [features](projekt/feature.md), [architecture](projekt/PROJEKT.md) and [open items](projekt/todo.md) are in German.

**Language:** The dashboard speaks English and German. It starts in the language of your browser (German for German browsers, otherwise English); **Settings → Language** sets it per device. More languages are welcome: see [Adding a language](#adding-a-language). Server logs are in English.

> **The login is experimental:** It is off at first, so anyone on the LAN can see and change the collection. The passkey and password checks are custom code without an independent security review; passkeys have only been tested with a virtual device so far.

**Node64 is optional.** Some sections describe the connection to Node64, a gateway with local DNS (DNS64) and a reverse proxy (PROXY64). Without Node64 you only miss the automatic creation of names like `frigate.lab`; for HTTPS with a valid certificate, any other reverse proxy works too.

## Getting started

```sh
git clone https://github.com/nicoloma89/homelab-links.git
cd homelab-links
cp .env.example .env
# Adjust DISCOVERY_NETWORK in .env to your LAN.
./start.sh
```

Your personal start collection can optionally live in `discovered.json`. `start.sh` copies it to the data volume on every start; without it the dashboard starts empty. `.env`, `discovered.json`, scan history and certificates are never added to the repository.

With Docker, the dashboard starts on port 80, and encrypted on port 443, together with the scanner:

- In the browser: `http://<server-ip>` or, [encrypted](#https-with-a-self-signed-certificate), `https://<server-ip>`
- Optionally, point `home.lab` to the IP of this server in your local DNS.
- Other names containing a dot, for example `lab.example.com`, have to be allowed in `.env` first (see [Allowed names](#allowed-names)).

Without Docker, the same dashboard including the scanner starts with Python 3 on port 8765. No Python packages are needed:

```sh
python3 -B server/server.py --port 8765
```

After changes to files or configuration:

```sh
docker compose up -d
```

## Finding and adding services

- The search covers name, description, tags, group, IP, port and URL. On the overview, a search also shows discoveries you have not saved yet. Enter opens the first match.
- New web interfaces appear on the overview under **New on your network**, and in full under **Discover**. Clicking a tile opens it, **+** adds it right away, **Add all** adds a whole group. The cross hides a discovery; the settings can bring it back.
- **⋯** lets you edit name, address, group, description, tags and icon. Example: name `Frigate`, tags `cam, camera, video, garage`.
- **Change the icon:** **⋯** → tap the icon next to the name, choose one of the icons or your own emoji, and save.
- Stars mark favorites. You can choose between tiles and a list view.
- **Settings → Tile size → Mini** turns the tiles into small squares, set per device.
- The collection lives on the server and is the same on all devices. Collections already stored in browsers are merged once when first opened; a copy stays in the browser under `homelab-backup-vor-server`.
- The accent color can be chosen per device in the settings.
- The settings offer JSON export and import, including subgroups, descriptions, tags and favorites. An import replaces the collection on all devices.

## Groups, subgroups and tags

Every service can have a freely named **group**, a **subgroup** and several **tags**. Example: `Business → Cameras → Frigate`, with the tags `cam, video, garage`.

- On a PC, drag a tile and drop it on a tag, on **New tag** or on a group. Tags are added, the group is changed. New discoveries are saved in the process.
- Use **⋯** on a card to edit group, subgroup and tags. New names can be typed directly; existing names are suggested.
- The collection is shown by group and sorted by subgroup within it. The sidebar shows the subgroups of the selected group.
- Group, subgroup and tag filters can be combined. The **Tags** button opens the tag filters; in the list view, tags can also be clicked on the services themselves.
- Separate tags with commas; terms like `smart home` then stay a single tag. Older lists without commas are still supported.
- Subgroups and tags are kept when saving, exporting and importing.
- The built-in groups are stored under their German names, for example `Kameras` for Cameras, and translated only for display. You will see these names in exports. Names, groups and tags you enter yourself are never translated.

## Day, night and login

- **Day and night:** Settings → "System", "Day" or "Night". "System" follows the setting of your device. On a PC, the sun/moon icon next to the search switches directly.
- **Login:** Settings → "Require login". At a trusted HTTPS address with a name it uses a passkey, otherwise a password.
- **With a passkey:** When you first turn it on, your device sets up a passkey (PIN, fingerprint or face). After that, links and scan results are only visible after signing in, on all devices. You can turn it off again at any time.
- **With a password:** at least 8 characters, ideally one you use nowhere else. Without HTTPS it is sent unencrypted across your home network. After five wrong attempts the device is blocked for 15 minutes.
- **Automatic lock:** after 5 or 15 minutes, 1 or 8 hours without activity, or never. The lock next to the search locks immediately.
- **More devices:** Add passkeys on a device that is signed in. The browser also offers to use a phone via QR code. Synced passkeys work on all devices of the same account.

Passkeys need a **trusted HTTPS address with a name**. Browsers do not allow them at the LAN IP or with the self-signed certificate; use the password there. The setup is described under [HTTPS on the LAN only](#https-on-the-lan-only-with-node64--proxy64). A passkey is valid for that one address only. If there is also a password, you can use it to sign in at the IP too; without a password, the dashboard is locked there.

Lost your passkey or forgot your password? Run this on the server; it deletes both and turns the login off, the collection stays:

```sh
docker compose exec discovery python3 -B /app/server/server.py --reset-login
```

The login protects the dashboard, not the linked services. Those still need their own passwords.

## Switching devices from the search

Shelly, WLED and Tasmota can be switched right from the search field: type "hall off" and press Enter.

1. Turn on the login. Without it, the server refuses to switch.
2. Tap **⋯** on the device and choose the output under "Switch from the search field".

The device has to be saved with `http` and its IP from the scanned network, and must not require its own password. If it has several outputs, save it once per output with a different end of the address, for example `http://192.168.1.50/#2`.

## Reachable from the home network only

nginx only answers requests from private networks, everything else gets `403`. This holds even if a port is opened by accident later or a proxy faces the internet: behind a proxy on the LAN, the original address from `X-Forwarded-For` counts. The proxy has to set this header. In addition, `robots.txt` and `X-Robots-Tag` tell search engines not to index the page.

### HTTPS with a self-signed certificate

At `https://<server-ip>` the connection is encrypted, including the password. On the first start the web container creates a certificate for this, valid for ten years and stored in the volume `homelab-links_https-certificate`. HTTP stays available alongside and is not redirected.

- **The browser shows a warning** because it does not trust the certificate: **Advanced → Proceed to …**. Some browsers forget the exception after a while and ask again.
- **Passkeys, app installation and offline start do not work with it.** They need a certificate the browser trusts, see [HTTPS with Node64 / PROXY64](#https-on-the-lan-only-with-node64--proxy64).
- **Port 443 already in use?** Set for example `HTTPS_PORT=8443` in `.env` and open `https://<server-ip>:8443`.
- **Your own certificate:** copy it into the volume as `cert.pem` (including intermediate certificates) and `key.pem` and restart the container. It is neither overwritten nor renewed.

  ```sh
  docker cp cert.pem homelab-home:/etc/nginx/https/cert.pem
  docker cp key.pem homelab-home:/etc/nginx/https/key.pem
  docker restart homelab-home
  ```

Without Docker, when started directly with Python, there is only HTTP.

### Allowed names

The server only answers when the dashboard is opened at an IP address, `localhost`, a host name without a dot, or `home.lab`. This prevents a foreign website from pointing its own name at the server and reading or changing the collection (DNS rebinding). Add your own names to `.env`, without port and separated by commas:

```dotenv
ALLOWED_HOSTS=lab.example.com,server.fritz.box
```

Then recreate the containers.

When you are away, connect to your home network through a VPN. A tunnel running on the server itself that does not set an `X-Forwarded-For` header would count as the home network. When started directly with Python without nginx, this restriction does not apply.

## Installing it as an app on Android

The dashboard comes with a web app manifest, app icons in 192 and 512 pixels, a service worker and an install button. It starts as a standalone app without Chrome's address bar; favorites and discovery are available as app shortcuts.

1. Open the dashboard in Chrome at a **trusted HTTPS address**.
2. Tap **Install app** as soon as Chrome enables the button. Alternatively use **Install app** or **Add to Home screen** in the Chrome menu.
3. Open the installed app with its home.lab icon.

`http://<LAN-IP>` and the self-signed certificate are not enough for the automatic PWA installation and service workers. Trusted HTTPS is also possible on the LAN only: point your own subdomain to the server in your local DNS, issue the certificate through a DNS-01 challenge, and restrict access to the LAN in the web server. This needs neither public A/AAAA records for the app nor port forwarding on the router.

Offline, a copy of the collection stays readable; changes need a connection to the server. LAN devices and their web interfaces still need a network connection. The service worker only stores the app files; API responses, the personal start configuration and scan results are not cached. The app never claims to know the current reachability while offline.

When you switch from the IP address to the HTTPS domain, the collection stays, because it lives on the server. Only language, color, day/night and tile size are set anew per address.

### HTTPS on the LAN only with Node64 / PROXY64

An existing Node64 proxy takes care of HTTPS. The app domain has to be listed in `ALLOWED_HOSTS` (see [Allowed names](#allowed-names)). Name resolution and forwarding are separate:

```text
Android / Chrome
  → local DNS: lab.example.com → LAN IP of Node64
  → PROXY64: HTTPS + "LAN only" access list
  → dashboard server: http://<dashboard-LAN-IP>:80
```

In PROXY64, create a proxy host for the domain with target `http`, the dashboard IP and port `80`. Force SSL, choose a valid certificate for the domain or a matching wildcard certificate, and use an access list that only allows your own LAN. For LAN-only use, a new certificate has to be issued through DNS-01; HTTP-01 would require public access. Existing certificates and DNS credentials in Node64 can be reused.

In your local DNS (Pi-hole or DNS64, whichever your devices actually use), the app domain points **to the proxy**, not directly to the dashboard server. No CDN tunnel and no port forwarding on the router are needed.

To set this up through the Node64 API, a key from **API → API keys** can be stored locally:

```sh
python3 scripts/connect-node64.py https://192.168.1.2:8080
```

The helper script asks for the API key without showing it and stores it only locally in `.secrets/node64.json` (mode 600, excluded from Git). It pins the fingerprint of the Node64 certificate for later API calls. It does not change any proxy configuration. The key does not belong in chats, Git or shell command lines. An MCP key does not work for changes; the Node64 MCP interface is read-only.

### Intranet names (frigate.lab)

With access to Node64, home.lab creates readable addresses: `http://192.168.1.50:5000` becomes `http://frigate.lab`, `https://192.168.1.10:8006` becomes `https://proxmox.lab`. Enter the access under **Settings → Intranet names**; the connection is checked before saving. Alternatively, add it to `.env` and recreate the containers:

```dotenv
NODE64_URL=https://192.168.1.2:8080
NODE64_API_KEY=node64_…
NODE64_DOMAIN=lab
```

After that, the editor of a service has the field **Intranet name** with a suggestion based on the name of the service. Saving creates a DNS64 record and a PROXY64 host in Node64; the tile then opens the name. The original address is kept so that scanning and reachability continue to work.

- Requirements: your devices use DNS64 as their DNS server, or their DNS server asks Node64 for that domain (in Pi-hole 6 under **Settings → All settings → Miscellaneous → misc.dnsmasq_lines**, the line `server=/lab/192.168.1.2` with the IP of Node64). PROXY64 also needs an access list that only allows the LAN. Without such a list nothing is created, because PROXY64 may also serve public sites.
- It only works for services with a private IP address.
- Services with `https` keep HTTPS, all others use HTTP. Proxmox, for example, only allows signing in over HTTPS. If Node64 has no matching certificate, a self-signed one is created; the browser then shows a warning the first time.
- For HTTPS, port 443 of Node64 has to be reachable on the LAN. If Node64 listens on a different port internally, set the external HTTPS port to 443 in its port settings. If no HTTPS port is reachable, home.lab creates nothing and tells you so.
- Names already taken are never overwritten. If an existing name already points to the same service, it is used.
- Clearing the field or deleting the service removes the entries again, but only those created by home.lab. After an import or after loading the default list, old entries stay in Node64.
- The certificate of Node64 is remembered on first contact (`node64-certificate.json` next to the collection). If it changes, the key is no longer sent; then enter the new SHA-256 fingerprint in the settings (or as `NODE64_FINGERPRINT`).
- While the login is off, anyone on the LAN can create such names. The API key itself only leaves the server towards Node64 and is never shown in the dashboard. With a new address or fingerprint it has to be entered again.

## Automatic network scan

The scanner keeps running while the dashboard is closed. Default: `192.168.1.0/24`, every five minutes. It checks the configured TCP ports in parallel with limited timeouts. An open port only counts as a web endpoint once it gives an actual HTTP response. Page titles and, where available, DNS device names are evaluated. Known device families such as ESPHome, Tasmota, Shelly and WLED, and services such as Frigate, Paperless and Proxmox, get matching suggestions. Unknown HTTP interfaces are found as well.

What the page says about itself takes precedence over the name of the server: Grafana on a host called `docker-host` is still suggested as Grafana. Names are suggestions and can be changed at any time.

- The scan covers the configured web ports, **not a full scan of all 65,535 ports**. The default list includes 80, 443, 81, 3000, 5000, 5678, 8000, 8006, 8007, 8070, 8080, 8090, 8123, 8443, 8971 and 9443, among others.
- 404 and server errors count for the status of existing links, but are not suggested as a new usable interface. Login pages (401/403) stay visible.
- Results are updated after a completed scan. The status describes the last check of host and port; it is not a continuous live measurement and does not confirm every subpath you change later.
- Up to three redirects are followed within the same endpoint. Known subpaths from `discovered.json` serve as hints. Redirects to other hosts are not fetched.
- Self-signed HTTPS certificates are accepted for detection; the check in your own browser is unaffected. No credentials are ever sent.
- Devices that are temporarily unreachable keep their history with `firstSeen` and `lastSeen`; after 30 days without a response they are removed. Only reachable devices are suggested.
- Scan history: Docker volume `homelab-links_discovery-data`, without Docker `.data/discovery.json`. `discovered.json` remains a file of hints; a purely static web server shows it explicitly as a scan file that was not checked live.

What changed between two scans is listed in the **Logbook** next to "Scan now".

### Configuration

Network, interval, DNS servers and ports can be changed in the dashboard under **Settings → Automatic scan**, without a restart. These values take precedence over `.env`; **Reset** goes back to `.env`. If a passkey or password is set up, the dashboard asks for it first.

The DNS servers only provide the device names. They are asked in order and the first match counts. Your router usually knows most names, so it belongs in the list.

A `.env` next to `docker-compose.yml` can contain, for example:

```dotenv
DISCOVERY_NETWORK=192.168.1.0/24
DISCOVERY_INTERVAL=300
DISCOVERY_TIMEOUT=0.4
DISCOVERY_PORTS=80,443,81,3000,5000,5678,8000,8006,8007,8070,8080,8090,8123,8443,8971,9443
DISCOVERY_DNS=192.168.1.2,192.168.1.1
```

`DISCOVERY_NETWORK` accepts a private IPv4 network with at most 1024 addresses. `DISCOVERY_INTERVAL` is at least 60 seconds. At most 64 ports can be given. Recreate the containers after a change. The same environment variables work when starting directly with Python; `python3 server/server.py --help` also shows the command line options.

Scan once by hand and update the file of hints:

```sh
./scripts/scan-ports.sh
# Or a different network and output file:
./scripts/scan-ports.sh --network 192.168.1.0/24 --output /tmp/scan.json
```

The dashboard uses `/api/discovery` for results and `/api/scan` to start a scan. Simultaneous scans are merged. nginx forwards the API internally to the Python service; the scanner needs no published Docker ports and no privileged network access.

## Testing

```sh
PYTHONPATH=server python3 -m unittest discover -s tests -v
node --check web/app.js
docker compose config -q
```

Among other things, the regression tests cover unknown ESPs, several projects on one host, HTTP redirects, DNS compression, behavior during device outages, the API, and missing translations.

## Adding a language

Each language is one file in [`web/languages`](web/languages). To add French, for example:

1. Copy `en.json` to `fr.json`. The German text on the left is the key and stays as it is; translate the English text on the right.
2. Add the line `fr:'Français',` to [`list.js`](web/languages/list.js). The language then appears under **Settings → Language** and is chosen automatically in French browsers.
3. Run the tests. They report mistakes and how much is translated.

Keep placeholders such as `{name}` unchanged. A translation does not have to be complete: remove the lines you have not translated yet, and the dashboard shows those texts in English. The most visible texts come first in the file.

Two limits: texts only distinguish singular and plural, and the layout only runs from left to right. The name of the installed app and its shortcuts exist only in German and English.

## License

[MIT](LICENSE)
