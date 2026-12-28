# home.lab

**English** · [Deutsch](README.md)

**A painkiller for anyone who runs more services at home than they can remember IP addresses for.**

If your home network has cameras, smart home devices, a NAS and a few Docker containers, you know the problem: what was the address of Frigate again? Port 5000 or 8971? home.lab is the one start page that has everything. Type "camera", press Enter and you are there.

> **The interface is currently in German only.** This page gives the German labels in bold, followed by their meaning in English. The other documents linked from here are in German too.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bilder/startseite-nacht.png">
  <img src="docs/bilder/startseite-tag.png" alt="home.lab start page: search box, quick access and services sorted by group">
</picture>

## What problems does home.lab solve?

| The annoyance | What home.lab does |
| --- | --- |
| You look up IPs and ports in notes, bookmarks or your router. | Every service has a name, a group and keywords. Search finds it even if all you remember is "invoice" and not "Paperless", as long as you have added that keyword. |
| Keeping a list of links by hand is tedious, so it goes stale. | home.lab scans your network every few minutes and suggests new web interfaces. One click adds them. |
| A device gets a new IP and the link is dead. | If the service is clearly identified at a new address, one click updates the link. |
| Something has gone down and you only notice when you need it. | The start page shows what has changed since your last visit and which favourites are not responding. |
| Your PC and your phone have different bookmarks. | The collection lives on your server and is the same on every device. |
| To switch a lamp you first have to open the right app. | Type "flur aus" ("hallway off"), press Enter: Shelly, WLED and Tasmota switch directly on the LAN, without a cloud. This requires the login to be on and the device to be enabled for switching. So far tested with simulated devices only. |

## What do you get out of it?

- **Less searching:** the things you open often move to the top by themselves.
- **Little upkeep:** new services are found for you, you only have to add them.
- **Your data stays with you:** there is no account and no cloud service. home.lab runs on your own server.

home.lab does not replace monitoring such as Uptime Kuma: the status comes from the last scan and is not a live measurement.

## What it looks like

All screenshots show sample data.

**Search:** "kamera" ("camera") also finds Frigate, because the service has that keyword. New finds are listed right below.

![Search for "kamera" with two saved matches and one new find](docs/bilder/suche.png)

**Discover (Entdecken):** new web interfaces on the network, added with **+**.

!["Entdecken" view with four new finds](docs/bilder/entdecken.png)

| Logbook: what has changed on the network | On the phone |
| --- | --- |
| <img src="docs/bilder/logbuch.png" width="480" alt="Logbook with new, moved and unreachable devices"> | <img src="docs/bilder/handy.png" width="260" alt="Start page on a phone"> |

## Good to know

This is a private hobby project for your own home network, not for use on the internet. You need Docker with Compose, or Python 3; no other packages are required. For an overview, see [features](projekt/feature.md), [architecture](projekt/PROJEKT.md) and [open tasks](projekt/todo.md). There is a [separate guide](docs/PORTAINER.md) for Portainer.

> **The login is experimental:** it is off at first, and while it is off anyone on the LAN can view and change the collection. The passkey and password checks are custom code that has not had an independent security review; passkeys have only been tested with a virtual device so far.

**Node64 is optional.** Some sections describe the integration with Node64, a gateway with local DNS (DNS64) and a reverse proxy (PROXY64). Without Node64, the only thing missing is the automatic creation of names such as `frigate.lab`; another reverse proxy works just as well for HTTPS with a valid certificate.

## Getting started

```sh
git clone https://github.com/nicoloma89/homelab-links.git
cd homelab-links
cp .env.example .env
# Set DISCOVERY_NETWORK in .env to match your LAN.
./start.sh
```

You can optionally keep a personal starter collection in `discovered.json`. `start.sh` copies it to the data volume on every start; if it is missing, the dashboard starts empty. `.env`, `discovered.json`, the scanner history and certificates are not committed to the repository.

With Docker, the dashboard starts on port 80 and, encrypted, on port 443, together with the discovery service:

- In the browser: `http://<server-IP>` or, [encrypted](#https-with-a-self-signed-certificate), `https://<server-IP>`
- Optionally, point `home.lab` to this server's IP in your local DNS.
- Other names containing a dot, such as `lab.example.com`, must first be allowed in `.env` (see [Allowed names](#allowed-names)).

Without Docker, the same dashboard including the discovery service starts with Python 3 on port 8765. No Python packages are needed:

```sh
python3 -B server/server.py --port 8765
```

After changing files or configuration:

```sh
docker compose up -d
```

## Finding and adding services

- Search covers names, descriptions, keywords, group, IP, port and URL. On the overview, a search also shows finds you have not saved yet. Enter opens the first match.
- New web interfaces appear on the overview under **Neu im Netzwerk** (new on the network), and in full under **Entdecken** (discover). Clicking a tile opens it, **+** adds it straight away, and **Alle hinzufügen** (add all) adds a whole group. The cross hides a find; you can bring it back in the settings.
- Use **⋯** to edit the name, address, group, description, keywords and icon. Example: name `Frigate`, keywords `Cam, Camera, Video, Shop`.
- **Changing the icon:** **⋯** → tap the icon next to the name, pick one of the icons or your own emoji, and save.
- Stars mark favourites. You can choose between tiles and a list view.
- **Einstellungen → Größe der Kacheln → Mini** (settings → tile size → mini) turns the tiles into small squares, set separately for each device.
- The collection lives on the server and is the same on every device. Collections already stored in browsers are merged once, the first time you open the page; a copy stays in the browser under `homelab-backup-vor-server`.
- The settings let you choose the accent colour for the current device.
- The settings offer JSON export and import, including subgroups, descriptions, tags and favourites. An import replaces the collection on all devices.

## Groups, subgroups and tags

Every service can have a **group** with any name you like, a **subgroup** and several **tags**. Example: `Business → Cameras → Frigate`, with the tags `Cam, Video, Shop`.

- On a PC, drag a tile and drop it on a tag, on **Neuer Tag** (new tag) or on a group. Tags are added, the group is changed. New finds are saved in the process.
- Use **⋯** on a card to edit its group, subgroup and tags. You can type new names directly; existing names are suggested.
- The collection is shown by group and sorted by subgroup within each group. The sidebar shows the subgroups of the selected group.
- Group, subgroup and tag filters can be combined. The **Tags** button opens the tag filters; in the list view you can also click tags directly on the services.
- Separate tags with commas; with a comma, terms such as `Smart Home` are kept as a single tag. Older keyword lists without commas are still supported.
- Subgroups and tags are kept when saving, exporting and importing. Existing collections remain usable.

## Day, night and login

- **Day and night:** **Einstellungen** (settings) → **System**, **Tag** (day) or **Nacht** (night). "System" follows the device setting. On a PC, the sun/moon icon next to the search box switches directly.
- **Login:** **Einstellungen → Login verlangen** (require login). Over a trusted HTTPS address with a name it uses a passkey, otherwise a password.
- **With a passkey:** when you first turn the login on, the device sets up a passkey (PIN, fingerprint or face). After that, links and scan results are visible only after signing in, on all devices. You can turn the login off again at any time.
- **With a password:** at least 8 characters, ideally one you use nowhere else. Without HTTPS it is sent unencrypted across your home network. After five wrong attempts the device is locked out for 15 minutes.
- **Automatic lock:** after 5 or 15 minutes, or 1 or 8 hours without activity, or never. The padlock next to the search box locks immediately.
- **More devices:** add passkeys on a device that is already signed in. The browser also offers to use a phone via QR code. Synced passkeys work on all devices of the same account.

Passkeys need a **trusted HTTPS address with a name**. Browsers do not allow them on the LAN IP or with the self-signed certificate; the password applies there. Setup is described under [HTTPS on the LAN only](#https-on-the-lan-only-via-node64--proxy64). A passkey is valid only for that one address. If there is also a password, you can use it to sign in via the IP as well; without a password the dashboard is locked there.

Lost your passkey or forgotten your password? Run this on the server. It deletes both and turns the login off; the collection stays:

```sh
docker compose exec discovery python3 -B /app/server/server.py --reset-login
```

The login protects the dashboard, not the services it links to. Those still need their own passwords.

## Switching devices from the search box

Shelly, WLED and Tasmota can be switched straight from the search box: type "flur aus" ("hallway off"), press Enter. The command is the name of the service followed by a German word: `an` or `ein` for on, `aus` for off.

1. Turn the login on. Without it, the server refuses to switch anything.
2. On the device, tap **⋯** and choose the output under **Über die Suche schalten** (switch from search).

The device must be saved with `http` and its IP from the scanned network, and must not require a password of its own. If it has several outputs, save it once per output with a different ending to the address, for example `http://192.168.1.50/#2`.

## Reachable only from your home network

nginx answers only requests from private networks; everything else gets a `403`. This also applies if a port is later opened by accident or a proxy faces the internet: with a proxy on the LAN, the original address from `X-Forwarded-For` counts. The proxy must set this header. In addition, `robots.txt` and `X-Robots-Tag` tell search engines not to index the page.

For access while you are away, use a VPN into your home network. A tunnel that runs on the server itself and does not set an `X-Forwarded-For` header would count as the home network. The restriction does not apply when you start directly with Python, without nginx.

### HTTPS with a self-signed certificate

The connection to `https://<server-IP>` is encrypted, including the password. On first start the web container creates a certificate for this, valid for ten years and stored in the volume `homelab-links_https-certificate`. HTTP stays available alongside it and is not redirected.

- **The browser shows a warning** because it does not trust the certificate: choose **Advanced → Proceed to …**. Some browsers forget the exception after a while and ask again.
- **Passkeys, app installation and offline start do not work with it.** They need a certificate the browser trusts, see [HTTPS via Node64 / PROXY64](#https-on-the-lan-only-via-node64--proxy64).
- **Port 443 already in use?** Set `HTTPS_PORT=8443` in `.env`, for example, and open `https://<server-IP>:8443`.
- **Your own certificate:** copy it into the volume as `cert.pem` (with intermediate certificates) and `key.pem`, then restart the container. It is not overwritten, and not renewed either.

  ```sh
  docker cp cert.pem homelab-home:/etc/nginx/https/cert.pem
  docker cp key.pem homelab-home:/etc/nginx/https/key.pem
  docker restart homelab-home
  ```

Without Docker, when starting directly with Python, only HTTP is available.

### Allowed names

The server responds only if the dashboard is opened via an IP address, `localhost`, a computer name without a dot, or `home.lab`. This prevents another website from pointing its own name at the server to read or change the collection (DNS rebinding). Add your own names to `.env`, without a port and separated by commas:

```dotenv
ALLOWED_HOSTS=lab.example.com,server.fritz.box
```

Then recreate the containers.

## Installing as an app on Android

The dashboard includes a web app manifest, app icons at 192 and 512 pixels, a service worker and an install button. It starts as a standalone app without Chrome's address bar; favourites and device discovery are available as app shortcuts.

1. Open the dashboard in Chrome via a **trusted HTTPS address**.
2. Tap **App installieren** (install app) as soon as Chrome enables the button. Alternatively, use **Install app** or **Add to Home screen** in the Chrome menu.
3. Open the installed app from its home.lab icon.

`http://<LAN-IP>` and the self-signed certificate are not enough for automatic PWA installation and service workers. Trusted HTTPS is possible on the LAN alone, too: point your own subdomain to the server in local DNS, issue the certificate with a DNS-01 challenge, and limit access to the LAN in the web server. This requires neither public A/AAAA records for the app nor port forwarding on the router.

A copy of the collection stays readable offline; changes need a connection to the server. LAN devices and their web interfaces still need a network connection. The service worker stores only the app files; API responses, the personal starter configuration and scan results are not cached. When offline, the dashboard makes no claim about whether a service is currently reachable.

When you move from the IP address to the HTTPS domain, the collection is kept, because it lives on the server. Only colour, day/night and tile size have to be set again for each address.

### HTTPS on the LAN only via Node64 / PROXY64

An existing Node64 proxy handles HTTPS. The app domain must be listed in `ALLOWED_HOSTS` (see [Allowed names](#allowed-names)). Name resolution and forwarding are separate:

```text
Android / Chrome
  → local DNS: lab.example.com → LAN IP of Node64
  → PROXY64: HTTPS + "LAN only" access list
  → dashboard server: http://<dashboard-LAN-IP>:80
```

In PROXY64, create a proxy host for the domain you want, with target `http`, the dashboard IP and port `80`. Force SSL, select a valid certificate for the domain or a matching wildcard certificate, and use an access list that allows only your own LAN. For LAN-only use, a new certificate must be issued via DNS-01; HTTP-01 would require public access. Existing certificate and DNS credentials in Node64 can be reused.

In local DNS (Pi-hole or DNS64, whichever your devices actually use), the app domain points **to the proxy**, not directly to the dashboard server. No CDN tunnel and no port forwarding on the router are needed.

For setup through the Node64 API, you can store a key from **API → API-Keys** locally:

```sh
python3 scripts/connect-node64.py https://192.168.1.2:8080
```

The helper script asks for the API key without showing it and stores it only locally in `.secrets/node64.json` (mode 600, excluded from Git). It pins the fingerprint of the Node64 certificate for later API calls. It does not change any proxy configuration. The key does not belong in chats, Git or shell command lines. An MCP key is not suitable for making changes; the Node64 MCP interface is read-only.

### Names on the intranet (frigate.lab)

With access to Node64, home.lab creates readable addresses: `http://192.168.1.50:5000` becomes `http://frigate.lab`, and `https://192.168.1.10:8006` becomes `https://proxmox.lab`. Enter the access details under **Einstellungen → Namen im Intranet** (settings → names on the intranet); the connection is checked before saving. Alternatively, put them in `.env` and recreate the containers:

```dotenv
NODE64_URL=https://192.168.1.2:8080
NODE64_API_KEY=node64_…
NODE64_DOMAIN=lab
```

After that, editing a service shows the field **Name im Intranet** (name on the intranet) with a suggestion based on the service's name. Saving creates a DNS64 entry and a PROXY64 host in Node64; the tile then opens the name. The original address stays saved so that discovery and reachability checks keep working.

- Requirement: your devices use DNS64 as their DNS server, or their DNS server asks Node64 for that suffix (in Pi-hole 6, under **Settings → All settings → Miscellaneous → misc.dnsmasq_lines**, the line `server=/lab/192.168.1.2` with the IP of Node64). PROXY64 also needs an access list that allows only the LAN. Without such a list nothing is created, because PROXY64 can serve public sites as well.
- It works only for services with a private IP address.
- Services using `https` keep HTTPS, all others run over HTTP. Proxmox, for example, allows sign-in only over HTTPS. If Node64 has no matching certificate, a self-signed one is created; the browser then shows a warning the first time you open it.
- For HTTPS, port 443 of Node64 must be reachable on the LAN. If Node64 listens on a different port internally, set the external HTTPS port (**HTTPS-Port von außen**) to 443 there under **Einstellungen → Ports**. If no HTTPS port is reachable, home.lab creates nothing and tells you so.
- Names already in use are not overwritten. If an existing name already points to the same service, it is adopted.
- Clearing the field or deleting the service removes the entries again, but only those created by home.lab. After an import or after loading the default list, old entries remain in Node64.
- The Node64 certificate is remembered on first contact (`node64-certificate.json` next to the collection). If it changes, the key is no longer sent; in that case enter the new SHA-256 fingerprint in the settings (or as `NODE64_FINGERPRINT`).
- While the login is off, anyone on the LAN can create such names. The API key itself leaves the server only towards Node64 and is never shown in the dashboard. If the address or fingerprint changes, it has to be entered again.

## Automatic network discovery

The discovery service keeps running when the dashboard is closed. Default: `192.168.1.0/24`, every five minutes. It checks the configured TCP ports in parallel with limited timeouts. An open port counts as a web endpoint only once it returns an actual HTTP response. Page titles and, where available, DNS device names are evaluated. Known device families such as ESPHome, Tasmota, Shelly and WLED, and services such as Frigate, Paperless, Proxmox and Preismonitor, get matching suggestions. Unknown HTTP interfaces are found as well.

What a web page reveals about its project takes precedence over the name of the server: a Preismonitor on a host called `docker-host` therefore stays a Preismonitor. Names are suggestions and can be changed at any time.

- Discovery covers the configured web ports, **not a full scan of all 65,535 ports**. The default list includes 80, 443, 81, 3000, 5000, 5678, 8000, 8006, 8007, 8070, 8080, 8090, 8123, 8443, 8971 and 9443, among others.
- 404 and server errors count towards the status of existing links but are not suggested as new usable interfaces. Login pages (401/403) stay visible.
- Results are updated after a scan completes. The status refers to the last check of host and port; it is not a continuous live measurement and does not confirm every subpath you later change by hand.
- Up to three redirects are followed within the same endpoint. Known subpaths from `discovered.json` serve as hints. Redirects to other hosts are not fetched.
- Self-signed HTTPS certificates are accepted for detection; the check in your own browser is unaffected. No credentials are sent.
- Devices that are temporarily unreachable keep their history with `firstSeen` and `lastSeen`; after 30 days without a response they are removed. Only reachable devices appear as suggestions.
- Scanner history: Docker volume `homelab-links_discovery-data`, or `.data/discovery.json` without Docker. The existing `discovered.json` remains a hint file; a purely static web server explicitly shows it as a scan file that has not been checked live.

What has changed between two scans is listed in the **Logbuch** (logbook) next to **Jetzt suchen** (scan now).

### Configuration

The network, interval, DNS servers and ports can be changed in the dashboard under **Einstellungen → Automatische Suche** (settings → automatic discovery), without a restart. These values take precedence over `.env`; **Zurücksetzen** (reset) goes back to `.env`. If a passkey or password has been set up, the dashboard asks for it first.

The DNS servers only provide device names. They are asked in order and the first match counts. The router usually knows most of the names, so it belongs in the list.

A `.env` next to `docker-compose.yml` can contain, for example:

```dotenv
DISCOVERY_NETWORK=192.168.1.0/24
DISCOVERY_INTERVAL=300
DISCOVERY_TIMEOUT=0.4
DISCOVERY_PORTS=80,443,81,3000,5000,5678,8000,8006,8007,8070,8080,8090,8123,8443,8971,9443
DISCOVERY_DNS=192.168.1.2,192.168.1.1
```

`DISCOVERY_NETWORK` accepts a private IPv4 network with at most 1024 addresses. `DISCOVERY_INTERVAL` is at least 60 seconds. At most 64 ports can be given. Recreate the containers after a change. The same environment variables work when starting directly with Python; `python3 server/server.py --help` also shows the command-line options.

To scan once by hand and update the hint file:

```sh
./scripts/scan-ports.sh
# Or a different network and output file:
./scripts/scan-ports.sh --network 192.168.1.0/24 --output /tmp/scan.json
```

The dashboard uses `/api/discovery` for results and `/api/scan` to trigger a scan. Simultaneous scans are combined. nginx passes the API on to the Python service internally; the discovery service needs no published Docker ports and no privileged network access.

## Running the checks

```sh
PYTHONPATH=server python3 -m unittest discover -s tests -v
node --check web/app.js
docker compose config -q
```

Among other things, the regression tests cover unknown ESP devices, several projects on one host, HTTP redirects, DNS compression, behaviour when devices go down, and the API.

## Licence

[MIT](LICENSE)
