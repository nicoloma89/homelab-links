# Running home.lab with Portainer

**English** · [Deutsch](PORTAINER.de.md)

For Docker on a single server (Docker Standalone) that also runs Portainer. The menu names come from the Portainer documentation (as of December 2026); older versions may differ.

Portainer fetches the project from Git and builds two images from it. The **Web editor is not enough**, because it only receives the Compose file and all other files are missing.

## 1. Preparation

**New installation:** continue with step 2.

**home.lab is already running through `start.sh` or `docker compose`:**

1. In the dashboard, export the collection as JSON under **Settings**.
2. Remove the old containers in the project folder, otherwise name and port are taken:

   ```sh
   docker compose down
   ```

   **Never use `down -v`:** it also deletes the collection and its backups.

Collection and login live in the volume `homelab-links_discovery-data`. The new stack picks it up automatically.

## 2. Create the stack

1. Open the environment in Portainer, then **Stacks → Add stack**.
2. Name: `homelab-links`
3. Choose **Git Repository** and fill in:

   | Field | Value |
   | --- | --- |
   | Source → **Create new source** (in older versions **Repository URL**) | `https://github.com/nicoloma89/homelab-links.git` |
   | Authentication | off, as long as the repository is public |
   | Repository reference | `refs/heads/main` |
   | Compose path | `docker-compose.yml` |
   | GitOps updates | off for now |
   | Enable relative path volumes | off, not needed |

4. Under **Environment variables**, enter the values from step 3. An existing `.env` can be loaded with **Load variables from .env file**.
5. **Deploy the stack**. The first start takes longer because the images are built.

After that, the dashboard is available at `http://<server-ip>`, and encrypted at `https://<server-ip>`. The browser shows a warning there because the certificate is self-signed (see [README](../README.md#https-with-a-self-signed-certificate)).

## 3. Environment variables

Usually the first one is enough. All others have a default. Network, interval, DNS servers, ports and Node64 can also be changed later in the dashboard under **Settings**; values saved there take precedence.

| Variable | Meaning | Default |
| --- | --- | --- |
| `DISCOVERY_NETWORK` | **Your home network**, for example `192.168.2.0/24` | `192.168.1.0/24` |
| `HTTP_PORT` | Port of the dashboard if 80 is in use | `80` |
| `HTTPS_PORT` | Port for HTTPS if 443 is in use | `443` |
| `HTTP_BIND_ADDRESS` | Bind to this address of the server only | `0.0.0.0` |
| `ALLOWED_HOSTS` | Your own names containing a dot, separated by commas | empty |
| `DISCOVERY_DNS` | DNS servers for device names, separated by commas | automatic |
| `DISCOVERY_INTERVAL` | Interval between scans in seconds, at least 60 | `300` |
| `DISCOVERY_TIMEOUT` | Timeout per port in seconds | `0.4` |
| `DISCOVERY_PORTS` | Ports to check, at most 64 | common web ports |
| `NODE64_URL`, `NODE64_API_KEY`, `NODE64_DOMAIN`, `NODE64_FINGERPRINT` | Optional: names like `frigate.lab` through Node64 | off |

The `NODE64_API_KEY` can be read by anyone who may open the stack in Portainer.

## 4. Check

Two containers should be running under **Containers**:

- `homelab-home`: user interface
- `homelab-links-discovery-1`: scanner, status **healthy**

`http://<server-ip>/api/health` answers with `{"ok":true}`.

## 5. Update

Open the stack and choose **Pull and redeploy**. **Leave "Re-pull image" turned off**: the images are built on the server and are not in any registry. If the option is on, they are not rebuilt and the old version keeps running.

It can be automated with **GitOps updates → Polling**, also without "Re-pull image". Every change on `main` then runs on your server without asking.

The collection is kept during updates.

## 6. Bring a start collection (optional)

Only needed if you have your own `discovered.json`. On the server, in the project folder:

```sh
docker cp discovered.json homelab-links-discovery-1:/data/discovered.json
docker restart homelab-links-discovery-1
```

## If something does not work

| Problem | Solution |
| --- | --- |
| `container name "/homelab-home" is already in use` | The old stack is still running, see step 1. |
| `port is already allocated` | Set `HTTP_PORT` (port 80) or `HTTPS_PORT` (port 443) to a free port, for example `8088` or `8443`. |
| `failed to read dockerfile` or missing files | The stack was created in the Web editor. Create it again as **Git Repository**. |
| `Unable to upgrade to tcp, received 200` | Portainer cannot build on remote environments. Use `./start.sh` directly on that server. |
| An update does not arrive | Turn off "Re-pull image" and choose **Pull and redeploy** again. |
| No devices are found | `DISCOVERY_NETWORK` does not match your home network. |
| "This name is not allowed" | Add the name to `ALLOWED_HOSTS` and redeploy. |
| Lost password or passkey | Open **Console** on the scanner container, choose `/bin/sh` and run `python3 -B /app/server/server.py --reset-login`. The collection stays. |
| Remove the stack but keep the data | When deleting the stack, do not delete the volume `homelab-links_discovery-data`. |

## Without Portainer

```sh
git clone https://github.com/nicoloma89/homelab-links.git
cd homelab-links
cp .env.example .env
```

Adjust `DISCOVERY_NETWORK` in `.env`, then run `./start.sh`. To update:

```sh
git pull && ./start.sh
```

Other user interfaces for Compose also need the whole project folder, not just `docker-compose.yml`.
