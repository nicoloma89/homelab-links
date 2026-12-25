# home.lab: Projektübersicht

Kompakter Einstieg in Zweck, Aufbau und Betrieb. Die ausführliche Anleitung steht in der [README](README.md).

## Zweck

home.lab ist eine Startseite für das Heimnetz. Dienste und Geräte werden als benannte Links gespeichert, damit man sich keine IPs und Ports merken muss. Ein Suchdienst findet regelmäßig neue Weboberflächen im LAN und schlägt sie zur Übernahme vor.

## Aufbau

```text
Browser / Android-App
  → homelab-home (nginx, Port 80)
      ├─ /       statische Dateien des Dashboards
      └─ /api/   → discovery (Python, Port 8766, nur intern)
                     → durchsucht das LAN
```

| Datei | Aufgabe |
| --- | --- |
| `docker-compose.yml` | Startet die beiden Container `homelab-home` und `discovery` |
| `nginx.conf` | Liefert das Dashboard aus und leitet `/api/` weiter |
| `server.py` | Netzwerksuche, Geräteerkennung und API; ohne Docker auch Webserver |
| `index.html`, `styles.css`, `app.js` | Oberfläche des Dashboards |
| `pwa.js`, `sw.js`, `manifest.webmanifest`, `icons/` | Installation als App und Offline-Start |
| `start.sh` | Startet mit Docker, sonst direkt mit Python |
| `scan-ports.sh` | Einmalige Suche, überschreibt standardmäßig `discovered.json` |
| `scripts/connect-node64.py` | Hinterlegt einen Node64-API-Key lokal |
| `test_server.py` | Tests für Suche, Erkennung und API |

## Wo liegen die Daten?

| Daten | Speicherort |
| --- | --- |
| Eigene Sammlung, Favoriten, ausgeblendete Funde | Local Storage des jeweiligen Browsers |
| Suchergebnisse und Historie | Docker-Volume `discovery-data`, ohne Docker `.data/discovery.json` |
| Startsammlung und Hinweise für die Erkennung | `discovered.json` (nicht in Git) |
| Netzwerkeinstellungen | `.env` (nicht in Git) |

**Die Sammlung wird nicht auf dem Server gesichert.** Jeder Browser und jede Dashboard-Adresse hat eine eigene Sammlung. Zum Sichern oder Umziehen den JSON-Export und -Import in den Einstellungen verwenden.

## Betrieb

Starten:

```sh
./start.sh
```

Status und Logs:

```sh
docker compose ps
docker compose logs --tail 50
```

Nach Änderungen an Dateien oder Konfiguration:

```sh
docker compose up -d --force-recreate
```

Prüfen:

```sh
python3 -m unittest -v test_server
curl http://localhost/api/health
```

## API

| Aufruf | Ergebnis |
| --- | --- |
| `GET /api/health` | Lebenszeichen des Suchdienstes |
| `GET /api/config` | Startsammlung aus `discovered.json` |
| `GET /api/discovery` | Suchergebnisse und Status der Suche |
| `POST /api/scan` | Startet eine Suche; benötigt den Header `X-Homelab-Request: 1` |

## Bekannte Stolperfallen

- **Reihenfolge nach einem Server-Neustart:** `depends_on` gilt nur bei `docker compose up`, nicht wenn Docker die Container selbst wieder startet. Deshalb löst nginx den Namen `discovery` erst bei der Anfrage auf (`resolver` in `nginx.conf`). Ein festes `proxy_pass http://discovery:8766;` kann nginx beim Start abbrechen lassen.
- **Nicht jeder Dienst wird gefunden:** Die Suche prüft nur die Ports aus `DISCOVERY_PORTS`.
- **„Erreichbar“ ist keine Live-Anzeige:** Der Status stammt aus der letzten Suche, standardmäßig alle fünf Minuten.
- **Doppelte Funde:** Antwortet ein Gerät über HTTP und HTTPS, erscheint es zweimal.
- **App-Installation:** Sie braucht eine vertrauenswürdige HTTPS-Adresse; der Aufruf über `http://<LAN-IP>` reicht nicht.
- **Kein Login:** Das Dashboard hat keine eigene Anmeldung. Es gehört nur ins LAN, nicht ins öffentliche Internet.
