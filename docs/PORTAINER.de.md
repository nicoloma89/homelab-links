# home.lab mit Portainer betreiben

[English](PORTAINER.md) · **Deutsch**

Für Docker auf einem einzelnen Server (Docker Standalone), auf dem auch Portainer läuft. Die Menünamen stammen aus der Portainer-Dokumentation (Stand Dezember 2026); in älteren Versionen können sie abweichen.

Portainer holt das Projekt aus Git und baut daraus zwei Images. Der **Web editor reicht nicht**, weil dort nur die Compose-Datei ankommt und die übrigen Dateien fehlen.

## 1. Vorbereiten

**Neue Installation:** weiter mit Schritt 2.

**home.lab läuft schon über `start.sh` oder `docker compose`:**

1. Im Dashboard unter **Einstellungen** die Sammlung als JSON exportieren.
2. Im Projektordner die alten Container entfernen, sonst sind Name und Port belegt:

   ```sh
   docker compose down
   ```

   **Niemals `down -v` verwenden:** Das löscht auch die Sammlung und ihre Sicherungen.

Sammlung und Login liegen im Volume `homelab-links_discovery-data`. Der neue Stack verwendet es automatisch weiter.

## 2. Stack anlegen

1. In Portainer die Umgebung öffnen, dann **Stacks → Add stack**.
2. Name: `homelab-links`
3. **Git Repository** wählen und ausfüllen:

   | Feld | Wert |
   | --- | --- |
   | Source → **Create new source** (in älteren Versionen **Repository URL**) | `https://github.com/nicoloma89/homelab-links.git` |
   | Authentication | aus, solange das Repository öffentlich ist |
   | Repository reference | `refs/heads/main` |
   | Compose path | `docker-compose.yml` |
   | GitOps updates | zunächst aus |
   | Enable relative path volumes | aus, wird nicht gebraucht |

4. Unter **Environment variables** die Werte aus Schritt 3 eintragen. Eine vorhandene `.env` lässt sich mit **Load variables from .env file** laden.
5. **Deploy the stack**. Der erste Start dauert länger, weil die Images gebaut werden.

Danach ist das Dashboard unter `http://<IP-des-Servers>` erreichbar, verschlüsselt unter `https://<IP-des-Servers>`. Dort warnt der Browser, weil das Zertifikat selbst signiert ist (siehe [README](../README.de.md#https-mit-selbst-signiertem-zertifikat)).

## 3. Umgebungsvariablen

Meist genügt die erste. Alle anderen haben einen Standardwert. Suchnetz, Abstand, DNS-Server, Ports und Node64 lassen sich später auch im Dashboard unter **Einstellungen** ändern; dort gespeicherte Werte haben Vorrang.

| Variable | Bedeutung | Standard |
| --- | --- | --- |
| `DISCOVERY_NETWORK` | **Dein Heimnetz**, zum Beispiel `192.168.2.0/24` | `192.168.1.0/24` |
| `HTTP_PORT` | Port des Dashboards, falls 80 belegt ist | `80` |
| `HTTPS_PORT` | Port für HTTPS, falls 443 belegt ist | `443` |
| `HTTP_BIND_ADDRESS` | Nur an diese Adresse des Servers binden | `0.0.0.0` |
| `ALLOWED_HOSTS` | Eigene Namen mit Punkt, durch Kommas getrennt | leer |
| `DISCOVERY_DNS` | DNS-Server für Gerätenamen, durch Kommas getrennt | automatisch |
| `DISCOVERY_INTERVAL` | Abstand der Suchen in Sekunden, mindestens 60 | `300` |
| `DISCOVERY_TIMEOUT` | Wartezeit je Port in Sekunden | `0.4` |
| `DISCOVERY_PORTS` | Zu prüfende Ports, höchstens 64 | übliche Web-Ports |
| `NODE64_URL`, `NODE64_API_KEY`, `NODE64_DOMAIN`, `NODE64_FINGERPRINT` | Optional: Namen wie `frigate.lab` über Node64 | aus |

Der `NODE64_API_KEY` ist für jeden lesbar, der den Stack in Portainer öffnen darf.

## 4. Prüfen

Unter **Containers** sollten zwei Container laufen:

- `homelab-home`: Oberfläche
- `homelab-links-discovery-1`: Suchdienst, Status **healthy**

`http://<IP-des-Servers>/api/health` antwortet mit `{"ok":true}`.

## 5. Aktualisieren

Den Stack öffnen und **Pull and redeploy** wählen. Dabei **Re-pull image ausgeschaltet lassen**: Die Images werden auf dem Server gebaut und liegen in keiner Registry. Ist die Option an, werden sie nicht neu gebaut und der alte Stand läuft weiter.

Automatisch geht es mit **GitOps updates → Polling**, ebenfalls ohne „Re-pull image“. Dann läuft jede Änderung auf `main` ohne Rückfrage auf dem Server.

Die Sammlung bleibt bei Updates erhalten.

## 6. Startsammlung übernehmen (optional)

Nur nötig, wenn es eine eigene `discovered.json` gibt. Auf dem Server im Projektordner:

```sh
docker cp discovered.json homelab-links-discovery-1:/data/discovered.json
docker restart homelab-links-discovery-1
```

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| `container name "/homelab-home" is already in use` | Der alte Stack läuft noch, siehe Schritt 1. |
| `port is already allocated` | `HTTP_PORT` (Port 80) oder `HTTPS_PORT` (Port 443) auf einen freien Port setzen, zum Beispiel `8088` oder `8443`. |
| `failed to read dockerfile` oder fehlende Dateien | Der Stack wurde im Web editor angelegt. Als **Git Repository** neu anlegen. |
| `Unable to upgrade to tcp, received 200` | Portainer kann auf entfernten Umgebungen nicht bauen. Dort `./start.sh` direkt auf dem Server verwenden. |
| Update kommt nicht an | „Re-pull image“ ausschalten und erneut **Pull and redeploy**. |
| Es werden keine Geräte gefunden | `DISCOVERY_NETWORK` passt nicht zum Heimnetz. |
| „Dieser Name ist nicht freigegeben“ | Den Namen in `ALLOWED_HOSTS` eintragen und neu bereitstellen. |
| Passwort oder Passkey verloren | Beim Suchdienst **Console** öffnen, `/bin/sh` wählen und `python3 -B /app/server/server.py --reset-login` ausführen. Die Sammlung bleibt. |
| Stack entfernen, Daten behalten | Beim Löschen des Stacks das Volume `homelab-links_discovery-data` nicht mitlöschen. |

## Ohne Portainer

```sh
git clone https://github.com/nicoloma89/homelab-links.git
cd homelab-links
cp .env.example .env
```

In der `.env` das Feld `DISCOVERY_NETWORK` anpassen, dann `./start.sh` ausführen. Aktualisieren:

```sh
git pull && ./start.sh
```

Andere Oberflächen für Compose brauchen ebenfalls den ganzen Projektordner, nicht nur die `docker-compose.yml`.
