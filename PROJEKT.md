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
                     → durchsucht das LAN und speichert die Sammlung
```

| Datei | Aufgabe |
| --- | --- |
| `docker-compose.yml` | Startet die beiden Container `homelab-home` und `discovery` |
| `nginx.conf` | Liefert das Dashboard aus, leitet `/api/` weiter und lässt nur das Heimnetz zu |
| `server.py` | Netzwerksuche, Geräteerkennung, gemeinsame Sammlung und API; ohne Docker auch Webserver |
| `auth.py` | Optionaler Login: Passkeys und Passwort prüfen, Sitzungen, Sperre |
| `node64.py` | Optional: Namen im Intranet über DNS64 und PROXY64 anlegen und entfernen |
| `index.html`, `styles.css`, `app.js` | Oberfläche des Dashboards |
| `pwa.js`, `sw.js`, `manifest.webmanifest`, `icons/` | Installation als App und Offline-Start |
| `start.sh` | Startet mit Docker, sonst direkt mit Python |
| `scan-ports.sh` | Einmalige Suche, überschreibt standardmäßig `discovered.json` |
| `scripts/connect-node64.py` | Hinterlegt einen Node64-API-Key lokal |
| `test_server.py`, `test_auth.py`, `test_node64.py` | Tests für Suche, Erkennung, Sammlung, API, Login und Intranet-Namen |

## Wo liegen die Daten?

| Daten | Speicherort |
| --- | --- |
| Sammlung, Favoriten, Klickzähler, ausgeblendete Funde | `collection.json` im Docker-Volume `discovery-data`, ohne Docker in `.data/`; daneben tägliche Sicherungen `collection-JJJJ-MM-TT.json` |
| Login-Einstellung, öffentliche Passkey-Schlüssel, Passwort und Sitzungen (nur als Hash) | `login.json` neben der Sammlung |
| Farbe, Tag/Nacht, Kachel- oder Listenansicht, Offline-Kopie | Local Storage des jeweiligen Browsers; bei aktivem Login ohne Offline-Kopie |
| Suchergebnisse und Historie | Docker-Volume `discovery-data`, ohne Docker `.data/discovery.json` |
| Startsammlung und Hinweise für die Erkennung | `discovered.json` (nicht in Git) |
| Netzwerkeinstellungen | `.env` (nicht in Git) |

**`docker compose down -v` löscht das Volume samt Sammlung und Sicherungen.** Vorher in den Einstellungen als JSON exportieren.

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
python3 -m unittest -v test_server test_auth test_node64
curl http://localhost/api/health
```

## API

| Aufruf | Ergebnis |
| --- | --- |
| `GET /api/health` | Lebenszeichen des Suchdienstes |
| `GET /api/config` | Startsammlung aus `discovered.json` |
| `GET /api/discovery` | Suchergebnisse und Status der Suche |
| `GET /api/collection` | Gemeinsame Sammlung |
| `POST /api/collection` | Einzelne Änderungen: `upsert`, `remove`, `ignore`, `unignore`, `open`, `usage`, `resetUsage`; benötigt denselben Header |
| `POST /api/intranet` | Name im Intranet setzen oder mit leerem Namen entfernen (`id`, `name`); nur mit Node64-Zugang, benötigt denselben Header |
| `GET /api/auth` | Login-Status; Passkeys nur nach Anmeldung |
| `POST /api/auth/…` | `register-options`, `register`, `login-options`, `login`, `logout`, `settings`, `remove`, `password-login`, `set-password`, `remove-password`; benötigt denselben Header |
| `POST /api/scan` | Startet eine Suche; benötigt den Header `X-Homelab-Request: 1` |

## Bekannte Stolperfallen

- **Reihenfolge nach einem Server-Neustart:** `depends_on` gilt nur bei `docker compose up`, nicht wenn Docker die Container selbst wieder startet. Deshalb löst nginx den Namen `discovery` erst bei der Anfrage auf (`resolver` in `nginx.conf`). Ein festes `proxy_pass http://discovery:8766;` kann nginx beim Start abbrechen lassen.
- **Nicht jeder Dienst wird gefunden:** Die Suche prüft nur die Ports aus `DISCOVERY_PORTS`.
- **„Erreichbar“ ist keine Live-Anzeige:** Der Status stammt aus der letzten Suche, standardmäßig alle fünf Minuten.
- **Neue Namen erst nach einer Suche:** Änderungen an der Erkennung in `server.py` wirken nach einem Neustart von `discovery` und der nächsten Suche. Schon gespeicherte Dienste behalten ihren Namen.
- **App-Installation:** Sie braucht eine vertrauenswürdige HTTPS-Adresse; der Aufruf über `http://<LAN-IP>` reicht nicht.
- **Login ist anfangs aus:** Dann kann jeder im LAN die Sammlung sehen und ändern. Bei aktivem Login antwortet die API ohne Anmeldung mit 401, außer `/api/health` und `/api/auth`.
- **Passkeys brauchen HTTPS mit Namen** und gelten nur für die Adresse, unter der sie eingerichtet wurden. Ohne HTTPS gilt das Passwort. Ändert sich die Domain, den Login vorher ausschalten.
- **Passkey verloren oder Passwort vergessen:** `docker compose exec discovery python3 -B /app/server.py --reset-login`
- **`login.json` beschädigt:** Der Suchdienst startet dann absichtlich nicht, statt das Dashboard offen anzuzeigen. Auch hier hilft das Zurücksetzen, dann mit `docker compose run --rm` statt `exec`.
- **Alte Browser-Sicherung:** Bei der Umstellung auf den Server blieb eine Kopie der Sammlung unter `homelab-backup-vor-server` im Browser. Die Sperre löscht sie nicht.
- **403 im Browser:** nginx hält das Gerät für extern. Zugelassen sind private Adressen; hinter einem Proxy zählt `X-Forwarded-For`.
- **„Dieser Name ist nicht freigegeben“:** Das Dashboard wurde über einen unbekannten Namen geöffnet. Den Namen in `.env` unter `ALLOWED_HOSTS` eintragen und die Container neu erstellen.
- **Cookies gelten je Host, nicht je Port:** Über die IP schickt der Browser das Anmelde-Cookie auch an andere Dienste auf demselben Server. Ein eigener Name für das Dashboard vermeidet das.
- **Nur fürs LAN:** Das Dashboard gehört nur ins LAN, nicht ins öffentliche Internet.
