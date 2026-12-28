# home.lab: Projektübersicht

Kompakter Einstieg in Zweck, Aufbau und Betrieb. Die ausführliche Anleitung steht in der [README](../README.de.md).

## Zweck

home.lab ist eine Startseite für das Heimnetz. Dienste und Geräte werden als benannte Links gespeichert, damit man sich keine IPs und Ports merken muss. Ein Suchdienst findet regelmäßig neue Weboberflächen im LAN und schlägt sie zur Übernahme vor.

## Aufbau

```text
Browser / Android-App
  → homelab-home (nginx, Port 80 und 443)
      ├─ /       statische Dateien des Dashboards
      └─ /api/   → discovery (Python, Port 8766, nur intern)
                     → durchsucht das LAN und speichert die Sammlung
```

| Datei | Aufgabe |
| --- | --- |
| `docker-compose.yml` | Startet die beiden Container `homelab-home` und `discovery` |
| `Dockerfile` | Baut die beiden Images; die Dateien sind darin enthalten |
| `server/nginx.conf` | Liefert das Dashboard aus, leitet `/api/` weiter und lässt nur das Heimnetz zu |
| `server/https-certificate.sh` | Legt beim ersten Start das selbst signierte Zertifikat an |
| `server/server.py` | Netzwerksuche, Geräteerkennung, gemeinsame Sammlung und API; ohne Docker auch Webserver |
| `server/auth.py` | Optionaler Login: Passkeys und Passwort prüfen, Sitzungen, Sperre |
| `server/logbook.py` | Netz-Logbuch: vergleicht zwei Suchen und hält Änderungen fest |
| `server/switches.py` | Schaltet freigegebene Shelly-, WLED- und Tasmota-Geräte im LAN |
| `server/node64.py` | Optional: Namen im Intranet über DNS64 und PROXY64 anlegen und entfernen |
| `server/settings.py` | Im Dashboard geänderte Einstellungen: prüfen, speichern, sofort anwenden |
| `web/`: `index.html`, `styles.css`, `app.js`, `settings.js` | Oberfläche des Dashboards; `settings.js` enthält die Server-Einstellungen |
| `web/i18n.js` | Umschaltung der Sprache; lädt die Übersetzung und startet danach die übrigen Skripte |
| `web/languages/` | Eine Datei je Sprache (`en.json` …) und die Liste der Sprachen (`list.js`); der deutsche Text ist jeweils der Schlüssel |
| `web/`: `pwa.js`, `sw.js`, `manifest.webmanifest`, `manifest.en.webmanifest`, `icons/` | Installation als App und Offline-Start |
| `start.sh` | Startet mit Docker, sonst direkt mit Python |
| `scripts/scan-ports.sh` | Einmalige Suche, überschreibt standardmäßig `discovered.json` |
| `scripts/connect-node64.py` | Hinterlegt einen Node64-API-Key lokal |
| `tests/` | Tests für Suche, Erkennung, Sammlung, API, Login, Logbuch, Schalten, Intranet-Namen und Übersetzung |
| `README.md`, `docs/PORTAINER.md` | Anleitungen auf Englisch; die deutschen Fassungen heißen `README.de.md` und `PORTAINER.de.md`. Änderungen immer in beiden nachziehen |
| `projekt/` | Projektunterlagen: Übersicht, Funktionen, Gestaltung, offene Punkte |

## Wo liegen die Daten?

| Daten | Speicherort |
| --- | --- |
| Sammlung, Favoriten, Klickzähler, ausgeblendete Funde | `collection.json` im Docker-Volume `homelab-links_discovery-data`, ohne Docker in `.data/`; daneben tägliche Sicherungen `collection-JJJJ-MM-TT.json` |
| Login-Einstellung, öffentliche Passkey-Schlüssel, Passwort und Sitzungen (nur als Hash) | `login.json` neben der Sammlung |
| Sprache, Farbe, Tag/Nacht, Kachelgröße, Kachel- oder Listenansicht, letzter Besuch, Offline-Kopie | Local Storage des jeweiligen Browsers; bei aktivem Login ohne Offline-Kopie |
| Suchergebnisse, Historie und Logbuch | Docker-Volume `homelab-links_discovery-data`, ohne Docker `.data/discovery.json` |
| Startsammlung und Hinweise für die Erkennung | `discovered.json` (nicht in Git); mit Docker als Kopie im selben Volume |
| HTTPS-Zertifikat mit Schlüssel | Docker-Volume `homelab-links_https-certificate` |
| Netzwerkeinstellungen | `.env` (nicht in Git); im Dashboard geänderte Werte und der dort eingegebene Node64-Key in `settings.json` neben der Sammlung, nur für den Suchdienst lesbar |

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
docker compose up -d
```

Prüfen:

```sh
PYTHONPATH=server python3 -m unittest discover -s tests -v
curl http://localhost/api/health
```

## API

| Aufruf | Ergebnis |
| --- | --- |
| `GET /api/health` | Lebenszeichen des Suchdienstes |
| `GET /api/config` | Startsammlung aus `discovered.json` |
| `GET /api/discovery` | Suchergebnisse und Status der Suche |
| `GET /api/log` | Netz-Logbuch, älteste Einträge zuerst; `lastEvent` in `/api/discovery` zeigt, ob es Neues gibt |
| `GET /api/collection` | Gemeinsame Sammlung |
| `POST /api/collection` | Einzelne Änderungen: `upsert`, `remove`, `ignore`, `unignore`, `open`, `usage`, `resetUsage`; benötigt denselben Header |
| `POST /api/intranet` | Name im Intranet setzen oder mit leerem Namen entfernen (`id`, `name`); nur mit Node64-Zugang, benötigt denselben Header |
| `GET /api/settings` | Einstellungen für Suche und Node64, ohne API-Key |
| `POST /api/settings` | Einstellungen ändern (`search`, `node64`) oder zurücksetzen (`reset`); braucht eine Anmeldung, sobald Passkey oder Passwort eingerichtet ist, benötigt denselben Header |
| `POST /api/switch` | Freigegebenes Gerät schalten (`id`, `on`); nur mit eingeschaltetem Login, benötigt denselben Header |
| `GET /api/auth` | Login-Status; Passkeys nur nach Anmeldung |
| `POST /api/auth/…` | `register-options`, `register`, `login-options`, `login`, `logout`, `settings`, `remove`, `password-login`, `set-password`, `remove-password`; benötigt denselben Header |
| `POST /api/scan` | Startet eine Suche; benötigt den Header `X-Homelab-Request: 1` |

## Bekannte Stolperfallen

- **Neuer Text in der Oberfläche:** Im Code auf Deutsch mit `t('…')` schreiben und in `web/languages/en.json` übersetzen. `tests/test_language.py` meldet fehlende englische Übersetzungen, auch für Fehlermeldungen des Servers. Andere Sprachen dürfen Lücken haben, dort erscheint der englische Text.
- **Die eingebauten Gruppen heißen in der Sammlung immer deutsch** (`Kameras`, `Netzwerk` …). Die englische Oberfläche übersetzt sie nur bei der Anzeige, damit alle Geräte dieselbe Sammlung nutzen. Logs und Befehle auf dem Server sind englisch.
- **Reihenfolge nach einem Server-Neustart:** `depends_on` gilt nur bei `docker compose up`, nicht wenn Docker die Container selbst wieder startet. Deshalb löst nginx den Namen `discovery` erst bei der Anfrage auf (`resolver` in `server/nginx.conf`). Ein festes `proxy_pass http://discovery:8766;` kann nginx beim Start abbrechen lassen.
- **Nicht jeder Dienst wird gefunden:** Die Suche prüft nur die Ports aus den Einstellungen.
- **`.env` geändert, aber nichts passiert:** Im Dashboard gespeicherte Werte haben Vorrang. Dort auf „Zurücksetzen“ tippen.
- **„Erreichbar“ ist keine Live-Anzeige:** Der Status stammt aus der letzten Suche, standardmäßig alle fünf Minuten.
- **Neue Namen erst nach einer Suche:** Änderungen an der Erkennung in `server/server.py` wirken nach `docker compose up -d` und der nächsten Suche. Schon gespeicherte Dienste behalten ihren Namen.
- **Neuer Name öffnet nicht:** Das Gerät muss Node64 direkt als DNS-Server nutzen. Fragt es die FRITZ!Box, kommt für `.lab`-Namen keine Antwort, auch wenn die FRITZ!Box selbst Node64 verwendet.
- **Schalten geht nur über IP und `http`:** Der Server erreicht damit ausschließlich Geräte im Suchnetz. Geräte mit eigenem Passwort lassen sich nicht schalten.
- **Mehrere Ausgänge an einem Gerät:** Das Gerät je Ausgang einmal speichern, mit unterschiedlichem Ende der Adresse, zum Beispiel `http://192.168.1.50/#2`.
- **Kurze Ausfälle fehlen im Logbuch:** Es vergleicht nur Suchergebnisse und wartet zwei Suchen ab, standardmäßig also rund zehn Minuten.
- **App-Installation:** Sie braucht eine vertrauenswürdige HTTPS-Adresse; der Aufruf über die LAN-IP oder mit dem selbst signierten Zertifikat reicht nicht.
- **Login ist anfangs aus:** Dann kann jeder im LAN die Sammlung sehen und ändern. Bei aktivem Login antwortet die API ohne Anmeldung mit 401, außer `/api/health` und `/api/auth`.
- **Passkeys brauchen HTTPS mit Namen und gültigem Zertifikat** und gelten nur für die Adresse, unter der sie eingerichtet wurden. Sonst gilt das Passwort.
- **HTTP und HTTPS haben getrennte Anmelde-Cookies:** Browser lassen ein `Secure`-Cookie nicht über HTTP ersetzen. Bei gleichem Namen käme man nach einer Anmeldung über HTTPS nicht mehr über HTTP hinein.
- **Domain ändert sich:** Den Login vorher ausschalten.
- **Passkey verloren oder Passwort vergessen:** `docker compose exec discovery python3 -B /app/server/server.py --reset-login`
- **`login.json` beschädigt:** Der Suchdienst startet dann absichtlich nicht, statt das Dashboard offen anzuzeigen. Auch hier hilft das Zurücksetzen, dann mit `docker compose run --rm` statt `exec`.
- **Alte Browser-Sicherung:** Bei der Umstellung auf den Server blieb eine Kopie der Sammlung unter `homelab-backup-vor-server` im Browser. Die Sperre löscht sie nicht.
- **403 im Browser:** nginx hält das Gerät für extern. Zugelassen sind private Adressen; hinter einem Proxy zählt `X-Forwarded-For`.
- **„Dieser Name ist nicht freigegeben“:** Das Dashboard wurde über einen unbekannten Namen geöffnet. Den Namen in `.env` unter `ALLOWED_HOSTS` eintragen und die Container neu erstellen.
- **Cookies gelten je Host, nicht je Port:** Über die IP schickt der Browser das Anmelde-Cookie auch an andere Dienste auf demselben Server. Ein eigener Name für das Dashboard vermeidet das.
- **Nur fürs LAN:** Das Dashboard gehört nur ins LAN, nicht ins öffentliche Internet.
