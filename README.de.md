# home.lab

[English](README.md) · **Deutsch**

**Ein Painkiller für alle, die zu Hause mehr Dienste betreiben, als sie sich IP-Adressen merken können.**

Wer ein Heimnetz mit Kameras, Smart Home, NAS und ein paar Docker-Containern hat, kennt das: Wie war noch mal die Adresse von Frigate? Port 5000 oder 8971? home.lab ist die eine Startseite, auf der alles steht. Du tippst „Kamera“, drückst Enter und bist da.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bilder/startseite-nacht.png">
  <img src="docs/bilder/startseite-tag.png" alt="Startseite von home.lab: Suchfeld, Schnellzugriff und Dienste nach Gruppen">
</picture>

## Welche Probleme löst home.lab?

| Das nervt | Das macht home.lab |
| --- | --- |
| Du suchst IP und Port in Notizen, Lesezeichen oder im Router. | Jeder Dienst hat einen Namen, eine Gruppe und Stichwörter. Die Suche findet ihn auch, wenn dir nur „Rechnung“ statt „Paperless“ einfällt, sofern du das Stichwort vergeben hast. |
| Eine Linkliste von Hand zu pflegen ist mühsam, also veraltet sie. | home.lab durchsucht dein Netz alle paar Minuten und schlägt neue Weboberflächen vor. Ein Klick übernimmt sie. |
| Ein Gerät bekommt eine neue IP und der Link ist tot. | Wird der Dienst eindeutig unter einer neuen Adresse gefunden, passt ein Klick den Link an. |
| Etwas ist ausgefallen und du merkst es erst, wenn du es brauchst. | Die Startseite zeigt, was sich seit deinem letzten Besuch geändert hat und welche Favoriten nicht antworten. |
| Am PC liegen andere Lesezeichen als am Handy. | Die Sammlung liegt auf deinem Server und ist auf allen Geräten gleich. |
| Für eine Lampe öffnest du erst die passende App. | „flur aus“ tippen, Enter: Shelly, WLED und Tasmota schalten direkt im LAN, ohne Cloud. Dafür muss der Login an und das Gerät freigegeben sein. Bisher nur mit nachgestellten Geräten getestet. |

## Was bringt dir das?

- **Weniger Sucherei:** Was du oft öffnest, rückt von selbst nach oben.
- **Wenig Pflege:** Neue Dienste werden gefunden, du musst sie nur noch übernehmen.
- **Deine Daten bleiben bei dir:** Es gibt kein Konto und keinen Cloud-Dienst. home.lab läuft auf deinem eigenen Server.

home.lab ersetzt keine Überwachung wie Uptime Kuma: Der Status stammt aus der letzten Suche und ist keine Live-Messung.

## So sieht es aus

Alle Bilder zeigen Beispieldaten.

**Suchen:** „kamera“ findet auch Frigate, weil der Dienst dieses Stichwort hat. Neue Funde stehen gleich darunter.

![Suche nach „kamera“ mit zwei gespeicherten Treffern und einem neuen Fund](docs/bilder/suche.png)

**Entdecken:** Neue Weboberflächen im Netz, mit **+** übernommen.

![Ansicht „Entdecken“ mit vier neuen Funden](docs/bilder/entdecken.png)

| Logbuch: was sich im Netz geändert hat | Am Handy |
| --- | --- |
| <img src="docs/bilder/logbuch.png" width="480" alt="Logbuch mit neuen, umgezogenen und ausgefallenen Geräten"> | <img src="docs/bilder/handy.png" width="260" alt="Startseite auf dem Handy"> |

## Gut zu wissen

Ein privates Hobbyprojekt für das eigene Heimnetz, nicht für den Betrieb im Internet. Voraussetzung ist Docker mit Compose oder Python 3; weitere Pakete braucht es nicht. Einen Überblick geben [Funktionen](projekt/feature.md), [Aufbau](projekt/PROJEKT.md) und [offene Punkte](projekt/todo.md). Für Portainer gibt es eine [eigene Anleitung](docs/PORTAINER.de.md).

> **Login ist experimentell:** Anfangs ist er aus, dann kann jeder im LAN die Sammlung sehen und ändern. Die Prüfung von Passkeys und Passwort ist eigener Code ohne unabhängige Sicherheitsprüfung; Passkeys wurden bisher nur mit einem virtuellen Gerät getestet.

**Node64 ist optional.** Einige Abschnitte beschreiben die Anbindung an Node64, ein Gateway mit lokalem DNS (DNS64) und Reverse-Proxy (PROXY64). Ohne Node64 fehlt nur das automatische Anlegen von Namen wie `frigate.lab`; für HTTPS mit gültigem Zertifikat eignet sich auch ein anderer Reverse-Proxy.

## Starten

```sh
cp .env.example .env
# DISCOVERY_NETWORK in .env an dein LAN anpassen.
./start.sh
```

Die persönliche Startsammlung liegt optional in `discovered.json`. `start.sh` kopiert sie bei jedem Start ins Daten-Volume; fehlt sie, startet das Dashboard leer. `.env`, `discovered.json`, Scanner-Historie und Zertifikate werden nicht ins Repository übernommen.

```sh
./start.sh
```

Mit Docker startet das Dashboard auf Port 80 und verschlüsselt auf Port 443, zusammen mit dem Suchdienst:

- Im Browser: `http://<IP-des-Servers>` oder [verschlüsselt](#https-mit-selbst-signiertem-zertifikat) `https://<IP-des-Servers>`
- Optional `home.lab` im lokalen DNS auf die IP dieses Servers zeigen lassen.
- Andere Namen mit Punkt, zum Beispiel `lab.example.com`, vorher in `.env` freigeben (siehe [Erlaubte Namen](#erlaubte-namen)).

Ohne Docker startet dasselbe Dashboard inklusive Suchdienst mit Python 3 auf Port 8765. Es werden keine Python-Pakete benötigt:

```sh
python3 -B server/server.py --port 8765
```

Bei Änderungen an Dateien oder Konfiguration:

```sh
docker compose up -d
```

## Wiederfinden und hinzufügen

- Die Suche berücksichtigt Namen, Beschreibung, Stichwörter, Gruppe, IP, Port und URL. Auf der Übersicht werden bei einer Suche auch noch nicht gespeicherte Funde angezeigt. Enter öffnet den ersten Treffer.
- Neue Weboberflächen stehen auf der Übersicht unter **Neu im Netzwerk**, vollständig unter **Entdecken**. Ein Klick auf die Kachel öffnet sie, **+** übernimmt sie sofort, **Alle hinzufügen** übernimmt eine ganze Gruppe. Mit dem Kreuz lässt sich ein Fund ausblenden; die Einstellungen können ihn wieder einblenden.
- Über **⋯** lassen sich Name, Adresse, Gruppe, Beschreibung, Stichwörter und Symbol bearbeiten. Beispiel: Name `Frigate`, Stichwörter `Cam, Kamera, Video, Laden`.
- **Symbol ändern:** **⋯** → auf das Symbol neben dem Namen tippen, eines der Symbole oder ein eigenes Emoji wählen und speichern.
- Sterne markieren Favoriten. Kacheln und Listenansicht stehen zur Auswahl.
- **Einstellungen → Größe der Kacheln → Mini** macht aus den Kacheln kleine Quadrate, je Gerät einstellbar.
- Die Sammlung liegt auf dem Server und ist auf allen Geräten gleich. Bereits in Browsern gespeicherte Sammlungen werden beim ersten Öffnen einmalig zusammengeführt; eine Kopie bleibt im Browser unter `homelab-backup-vor-server`.
- In den Einstellungen lässt sich die Akzentfarbe für das jeweilige Gerät wählen.
- **Sprache:** Deutsch oder Englisch. Anfangs gilt die Sprache des Browsers, unter **Einstellungen → Sprache** lässt sie sich je Gerät festlegen. Eigene Namen, Gruppen und Tags werden nicht übersetzt.
- Die Einstellungen bieten JSON-Export und -Import, einschließlich Untergruppen, Beschreibungen, Tags und Favoriten. Ein Import ersetzt die Sammlung auf allen Geräten.

## Gruppen, Untergruppen und Tags

Jeder Dienst kann eine frei benannte **Gruppe**, eine **Untergruppe** und mehrere **Tags** bekommen. Beispiel: `Geschäftlich → Kameras → Frigate`, mit den Tags `Cam, Video, Laden`.

- Am PC eine Kachel ziehen und auf einem Tag, auf **Neuer Tag** oder auf einer Gruppe ablegen. Tags kommen dazu, die Gruppe wird gewechselt. Neue Funde werden dabei gespeichert.
- Über **⋯** an einer Karte Gruppe, Untergruppe und Tags bearbeiten. Neue Namen lassen sich direkt eingeben; bestehende Namen werden vorgeschlagen.
- Die Sammlung wird nach Gruppe dargestellt und innerhalb davon nach Untergruppe sortiert. Die Seitenleiste zeigt die Untergruppen der ausgewählten Gruppe.
- Gruppen-, Untergruppen- und Tag-Filter lassen sich kombinieren. Die Tag-Filter öffnet der Knopf **Tags**; in der Listenansicht sind Tags auch direkt an den Diensten anklickbar.
- Tags mit Komma trennen; Begriffe wie `Smart Home` bleiben mit Komma als einzelner Tag erhalten. Ältere Stichwortlisten ohne Komma werden weiterhin unterstützt.
- Untergruppen und Tags bleiben beim Speichern, Export und Import erhalten. Bestehende Sammlungen bleiben nutzbar.

## Tag, Nacht und Login

- **Tag und Nacht:** Einstellungen → „System“, „Tag“ oder „Nacht“. „System“ folgt der Einstellung des Geräts. Das Sonne/Mond-Symbol neben der Suche schaltet am PC direkt um.
- **Login:** Einstellungen → „Login verlangen“. Über eine vertrauenswürdige HTTPS-Adresse mit Namen nutzt er einen Passkey, sonst ein Passwort.
- **Mit Passkey:** Beim ersten Einschalten richtet das Gerät einen Passkey ein (PIN, Finger oder Gesicht). Danach sind Links und Suchergebnisse auf allen Geräten nur nach Anmeldung sichtbar. Der Schalter lässt sich jederzeit wieder ausschalten.
- **Mit Passwort:** mindestens 8 Zeichen, am besten eins, das du sonst nirgends nutzt. Ohne HTTPS wird es unverschlüsselt durchs Heimnetz geschickt. Nach fünf falschen Versuchen ist das Gerät 15 Minuten gesperrt.
- **Automatische Sperre:** nach 5 oder 15 Minuten, 1 oder 8 Stunden ohne Bedienung oder nie. Das Schloss neben der Suche sperrt sofort.
- **Weitere Geräte:** Passkeys werden auf einem angemeldeten Gerät hinzugefügt. Dabei bietet der Browser auch an, ein Handy per QR-Code zu verwenden. Synchronisierte Passkeys funktionieren auf allen Geräten desselben Kontos.

Passkeys brauchen eine **vertrauenswürdige HTTPS-Adresse mit Namen**. Unter der LAN-IP oder mit dem selbst signierten Zertifikat erlauben Browser sie nicht; dort gilt das Passwort. Die Einrichtung steht unter „HTTPS ausschließlich im LAN“. Ein Passkey gilt nur für diese eine Adresse. Gibt es zusätzlich ein Passwort, funktioniert die Anmeldung damit auch über die IP; ohne Passwort ist das Dashboard dort gesperrt.

Passkey verloren oder Passwort vergessen? Auf dem Server ausführen; das löscht beides und schaltet den Login aus, die Sammlung bleibt:

```sh
docker compose exec discovery python3 -B /app/server/server.py --reset-login
```

Der Login schützt das Dashboard, nicht die verlinkten Dienste. Diese brauchen weiterhin eigene Passwörter.

## Geräte über die Suche schalten

Shelly, WLED und Tasmota lassen sich direkt aus dem Suchfeld schalten: „flur aus“ tippen, Enter.

1. Login einschalten. Ohne ihn lehnt der Server das Schalten ab.
2. Beim Gerät auf **⋯** tippen und unter „Über die Suche schalten“ den Ausgang wählen.

Das Gerät muss mit `http` und seiner IP aus dem Suchnetz gespeichert sein und darf kein eigenes Passwort verlangen. Hat es mehrere Ausgänge, speichere es je Ausgang einmal, mit unterschiedlichem Ende der Adresse, zum Beispiel `http://192.168.1.50/#2`.

## Nur im Heimnetz erreichbar

nginx beantwortet nur Anfragen aus privaten Netzen, alles andere bekommt `403`. Das gilt auch, wenn später versehentlich ein Port freigegeben wird oder ein Proxy ins Internet zeigt: Bei einem Proxy im LAN zählt die ursprüngliche Adresse aus `X-Forwarded-For`. Der Proxy muss diesen Header setzen. Zusätzlich verbieten `robots.txt` und `X-Robots-Tag` Suchmaschinen die Aufnahme.

### HTTPS mit selbst signiertem Zertifikat

Unter `https://<IP-des-Servers>` ist die Verbindung verschlüsselt, auch das Passwort. Beim ersten Start legt der Web-Container dafür ein Zertifikat an, zehn Jahre gültig und im Volume `homelab-links_https-certificate` gespeichert. HTTP bleibt daneben erreichbar und wird nicht umgeleitet.

- **Der Browser warnt**, weil er dem Zertifikat nicht vertraut: **Erweitert → Weiter zu …**. Manche Browser vergessen die Ausnahme nach einiger Zeit und fragen erneut.
- **Passkeys, App-Installation und Offline-Start gehen damit nicht.** Sie brauchen ein Zertifikat, dem der Browser vertraut, siehe [HTTPS über Node64 / PROXY64](#https-ausschließlich-im-lan-über-node64--proxy64).
- **Port 443 schon belegt?** In der `.env` zum Beispiel `HTTPS_PORT=8443` setzen und `https://<IP-des-Servers>:8443` öffnen.
- **Eigenes Zertifikat:** als `cert.pem` (mit Zwischenzertifikaten) und `key.pem` ins Volume kopieren und den Container neu starten. Es wird nicht überschrieben und auch nicht erneuert.

  ```sh
  docker cp cert.pem homelab-home:/etc/nginx/https/cert.pem
  docker cp key.pem homelab-home:/etc/nginx/https/key.pem
  docker restart homelab-home
  ```

Ohne Docker, beim direkten Start mit Python, gibt es nur HTTP.

### Erlaubte Namen

Der Server antwortet nur, wenn das Dashboard über eine IP-Adresse, `localhost`, einen Rechnernamen ohne Punkt oder `home.lab` geöffnet wird. Das verhindert, dass eine fremde Webseite ihren eigenen Namen auf den Server umleitet und so die Sammlung liest oder ändert (DNS-Rebinding). Eigene Namen kommen ohne Port und durch Kommas getrennt in die `.env`:

```dotenv
ALLOWED_HOSTS=lab.example.com,server.fritz.box
```

Danach die Container neu erstellen.

Von unterwegs geht der Zugriff über ein VPN ins Heimnetz. Ein Tunnel, der auf dem Server selbst läuft und keinen `X-Forwarded-For`-Header setzt, würde als Heimnetz gelten. Beim direkten Start mit Python ohne nginx greift die Sperre nicht.

## Als App auf Android installieren

Das Dashboard enthält ein Web-App-Manifest, App-Icons in 192 und 512 Pixeln, einen Service Worker und einen Installationsknopf. Es startet als eigenständige App ohne Chrome-Adressleiste; Favoriten und Gerätesuche sind als App-Schnellzugriffe verfügbar.

1. Das Dashboard in Chrome über eine **vertrauenswürdige HTTPS-Adresse** öffnen.
2. **App installieren** antippen, sobald Chrome den Knopf freigibt. Alternativ im Chrome-Menü **App installieren** bzw. **Zum Startbildschirm hinzufügen** verwenden.
3. Die installierte App über ihr home.lab-Icon öffnen.

`http://<LAN-IP>` und das selbst signierte Zertifikat reichen nicht für die automatische PWA-Installation und Service Worker. Vertrauenswürdiges HTTPS ist auch ausschließlich im LAN möglich: eigene Subdomain im lokalen DNS auf den Server zeigen lassen, Zertifikat per DNS-01-Prüfung ausstellen, Zugriff im Webserver auf das LAN begrenzen. Dafür sind weder öffentliche A/AAAA-Einträge für die App noch Router-Portfreigaben nötig.

Offline bleibt eine Kopie der Sammlung lesbar; Änderungen brauchen eine Verbindung zum Server. LAN-Geräte und deren Weboberflächen benötigen weiterhin eine Netzwerkverbindung. Der Service Worker speichert nur die App-Dateien; API-Antworten, persönliche Startkonfiguration und Scannergebnisse werden nicht zwischengespeichert. Aktuelle Erreichbarkeit wird offline ausdrücklich nicht behauptet.

Beim Wechsel von der IP-Adresse zur HTTPS-Domain bleibt die Sammlung erhalten, da sie auf dem Server liegt. Nur Farbe, Tag/Nacht und Kachelgröße gelten je Adresse neu.

### HTTPS ausschließlich im LAN über Node64 / PROXY64

Ein vorhandener Node64-Proxy übernimmt HTTPS. Die App-Domain muss in `ALLOWED_HOSTS` stehen (siehe [Erlaubte Namen](#erlaubte-namen)). Die Auflösung und Weiterleitung sind getrennt:

```text
Android / Chrome
  → lokales DNS: lab.example.com → LAN-IP von Node64
  → PROXY64: HTTPS + Zugriffsliste „nur LAN“
  → Dashboard-Server: http://<LAN-IP-des-Dashboards>:80
```

In PROXY64 wird ein Proxy-Host für die gewünschte Domain mit Ziel `http`, Dashboard-IP und Port `80` angelegt. SSL erzwingen, ein gültiges Zertifikat für die Domain bzw. ein passendes Wildcard-Zertifikat auswählen und eine Zugriffsliste verwenden, die ausschließlich das eigene LAN zulässt. Ein neues Zertifikat muss bei reinem LAN-Betrieb per DNS-01 ausgestellt werden; HTTP-01 würde öffentlichen Zugriff voraussetzen. Vorhandene Zertifikats- und DNS-Zugänge in Node64 können wiederverwendet werden.

Im lokalen DNS (Pi-hole oder DNS64, je nachdem, was die Geräte tatsächlich verwenden) zeigt die App-Domain **auf den Proxy**, nicht direkt auf den Dashboard-Server. Es werden kein CDN-Tunnel und keine Router-Portfreigaben benötigt.

Für die Einrichtung über die Node64-API kann ein Key aus **API → API-Keys** lokal hinterlegt werden:

```sh
python3 scripts/connect-node64.py https://192.168.1.2:8080
```

Das Hilfsskript fragt den API-Key verdeckt ab und speichert ihn nur lokal unter `.secrets/node64.json` (Modus 600, von Git ausgeschlossen). Es pinnt den Fingerabdruck des Node64-Zertifikats für nachfolgende API-Aufrufe. Es verändert keine Proxy-Konfiguration. Der Key gehört nicht in Chat, Git oder Shell-Befehlszeilen. Ein MCP-Schlüssel ist für Änderungen ungeeignet; die Node64-MCP-Schnittstelle ist nur lesend.

### Namen im Intranet (frigate.lab)

Mit Zugang zu Node64 legt home.lab lesbare Adressen an: aus `http://192.168.1.50:5000` wird `http://frigate.lab`, aus `https://192.168.1.10:8006` wird `https://proxmox.lab`. Den Zugang unter **Einstellungen → Namen im Intranet** eintragen; vor dem Speichern wird die Verbindung geprüft. Alternativ in `.env` eintragen und die Container neu erstellen:

```dotenv
NODE64_URL=https://192.168.1.2:8080
NODE64_API_KEY=node64_…
NODE64_DOMAIN=lab
```

Danach gibt es beim Bearbeiten eines Dienstes das Feld **Name im Intranet** mit einem Vorschlag aus dem Namen des Dienstes. Beim Speichern entstehen in Node64 ein DNS64-Eintrag und ein PROXY64-Host; die Kachel öffnet dann den Namen. Die ursprüngliche Adresse bleibt gespeichert, damit Suche und Erreichbarkeit weiter funktionieren.

- Voraussetzung: Die Geräte nutzen DNS64 als DNS-Server, oder ihr DNS-Server fragt für die Endung bei Node64 nach (in Pi-hole 6 unter **Settings → All settings → Miscellaneous → misc.dnsmasq_lines** die Zeile `server=/lab/192.168.1.2` mit der IP von Node64). Außerdem gibt es in PROXY64 eine Zugriffsliste, die nur das LAN erlaubt. Ohne solche Liste wird nichts angelegt, da PROXY64 auch öffentliche Seiten bedienen kann.
- Es geht nur für Dienste mit privater IP-Adresse.
- Dienste mit `https` behalten HTTPS, alle anderen laufen über HTTP. Proxmox zum Beispiel lässt die Anmeldung nur über HTTPS zu. Gibt es in Node64 kein passendes Zertifikat, wird ein selbst signiertes angelegt; der Browser warnt dann beim ersten Öffnen.
- Für HTTPS muss Port 443 von Node64 im LAN erreichbar sein. Lauscht Node64 intern auf einem anderen Port, dort unter **Einstellungen → Ports** den „HTTPS-Port von außen“ auf 443 stellen. Ist kein HTTPS-Port erreichbar, legt home.lab nichts an und meldet das.
- Schon vergebene Namen werden nicht überschrieben. Zeigt ein vorhandener Name bereits auf denselben Dienst, wird er übernommen.
- Leeren des Feldes oder Löschen des Dienstes entfernt die Einträge wieder, aber nur die von home.lab angelegten. Nach einem Import oder dem Laden der Standardliste bleiben alte Einträge in Node64 stehen.
- Das Zertifikat von Node64 wird beim ersten Kontakt gemerkt (`node64-certificate.json` neben der Sammlung). Ändert es sich, wird der Key nicht mehr gesendet; dann in den Einstellungen (oder als `NODE64_FINGERPRINT`) den neuen SHA-256-Fingerabdruck eintragen.
- Ohne eingeschalteten Login kann jeder im LAN solche Namen anlegen. Der API-Key selbst verlässt den Server nur Richtung Node64 und wird im Dashboard nie angezeigt. Bei neuer Adresse oder neuem Fingerabdruck muss er neu eingegeben werden.

## Automatische Netzwerksuche

Der Suchdienst läuft auch bei geschlossenem Dashboard. Standard: `192.168.1.0/24`, alle fünf Minuten. Er prüft konfigurierte TCP-Ports parallel mit begrenzten Zeitlimits. Ein offener Port zählt erst mit einer tatsächlichen HTTP-Antwort als Web-Endpunkt. Dazu werden Seitentitel und, soweit verfügbar, DNS-Gerätenamen ausgewertet. Bekannte Gerätefamilien wie ESPHome, Tasmota, Shelly und WLED sowie Dienste wie Frigate, Paperless, Proxmox und Preismonitor erhalten passende Vorschläge. Unbekannte HTTP-Oberflächen werden ebenfalls gefunden.

Projektmerkmale der jeweiligen Webseite haben Vorrang vor dem Namen des Servers: Ein Preismonitor auf einem Host namens `docker-host` bleibt dadurch ein Preismonitor. Namen sind Vorschläge und können jederzeit geändert werden.

- Die Suche umfasst die konfigurierten Web-Ports, **keinen vollständigen Scan aller 65.535 Ports**. Die Standardliste enthält unter anderem 80, 443, 81, 3000, 5000, 5678, 8000, 8006, 8007, 8070, 8080, 8090, 8123, 8443, 8971 und 9443.
- 404- und Serverfehler werden für den Status vorhandener Links berücksichtigt, aber nicht als neue nutzbare Oberfläche vorgeschlagen. Login-Seiten (401/403) bleiben sichtbar.
- Die Suchergebnisse werden nach einem abgeschlossenen Scan aktualisiert. Der Status bezeichnet die letzte Prüfung von Host und Port; er ist keine dauerhafte Live-Messung und bestätigt nicht jeden später manuell geänderten Unterpfad.
- Bis zu drei Weiterleitungen werden innerhalb desselben Endpunkts verfolgt. Bekannte Unterpfade aus `discovered.json` dienen als Hinweise. Weiterleitungen auf andere Hosts werden nicht abgerufen.
- Selbst signierte HTTPS-Zertifikate werden für die Erkennung akzeptiert; die Prüfung im eigenen Browser bleibt unverändert. Es werden keine Anmeldedaten gesendet.
- Vorübergehend nicht erreichbare Geräte behalten ihre Historie mit `firstSeen` und `lastSeen`; nach 30 Tagen ohne Antwort werden sie entfernt. Nur erreichbare Geräte erscheinen als Vorschläge.
- Scanner-Historie: Docker-Volume `homelab-links_discovery-data`, ohne Docker `.data/discovery.json`. Die bisherige `discovered.json` bleibt eine Hinweisdatei; ein bloßer statischer Webserver zeigt diese ausdrücklich als nicht live geprüfte Scan-Datei an.

Was sich zwischen zwei Suchen geändert hat, steht im **Logbuch** neben „Jetzt suchen“.

### Konfiguration

Suchnetz, Abstand, DNS-Server und Ports lassen sich im Dashboard unter **Einstellungen → Automatische Suche** ändern, ohne Neustart. Diese Werte haben Vorrang vor der `.env`; **Zurücksetzen** übernimmt wieder die `.env`. Ist ein Passkey oder Passwort eingerichtet, fragt das Dashboard vorher danach.

Die DNS-Server liefern nur die Gerätenamen. Sie werden der Reihe nach gefragt, der erste Treffer zählt. Meist kennt der Router die meisten Namen und gehört deshalb in die Liste.

Eine `.env` neben `docker-compose.yml` kann beispielsweise enthalten:

```dotenv
DISCOVERY_NETWORK=192.168.1.0/24
DISCOVERY_INTERVAL=300
DISCOVERY_TIMEOUT=0.4
DISCOVERY_PORTS=80,443,81,3000,5000,5678,8000,8006,8007,8070,8080,8090,8123,8443,8971,9443
DISCOVERY_DNS=192.168.1.2,192.168.1.1
```

`DISCOVERY_NETWORK` akzeptiert ein privates IPv4-Netz mit maximal 1024 Adressen. `DISCOVERY_INTERVAL` beträgt mindestens 60 Sekunden. Es können maximal 64 Ports angegeben werden. Nach einer Änderung die Container neu erstellen. Die gleichen Umgebungsvariablen funktionieren beim direkten Python-Start; `python3 server/server.py --help` zeigt außerdem die CLI-Optionen.

Einmal manuell scannen und die Hinweisdatei aktualisieren:

```sh
./scripts/scan-ports.sh
# Oder ein anderes Netz und eine andere Ausgabedatei:
./scripts/scan-ports.sh --network 192.168.1.0/24 --output /tmp/scan.json
```

Das Dashboard verwendet `/api/discovery` für Ergebnisse und `/api/scan` zum Anstoßen einer Suche. Gleichzeitige Scans werden zusammengefasst. Nginx gibt die API intern an den Python-Dienst weiter; der Suchdienst benötigt keine veröffentlichten Docker-Ports oder privilegierten Netzwerkzugriff.

## Prüfen

```sh
PYTHONPATH=server python3 -m unittest discover -s tests -v
node --check web/app.js
docker compose config -q
```

Die Regressionstests prüfen unter anderem unbekannte ESPs, mehrere Projekte auf einem Host, HTTP-Weiterleitungen, DNS-Komprimierung, das Verhalten bei Geräteausfällen und die API.

## Eine Sprache ergänzen

Jede Sprache ist eine Datei in [`web/languages`](web/languages). So kommt zum Beispiel Französisch dazu:

1. `en.json` als `fr.json` kopieren. Der deutsche Text links ist der Schlüssel und bleibt stehen, übersetzt wird der englische Text rechts.
2. In [`list.js`](web/languages/list.js) die Zeile `fr:'Français',` ergänzen. Danach steht die Sprache unter **Einstellungen → Sprache** und wird in französischen Browsern automatisch gewählt.
3. Die Tests starten. Sie melden Fehler und wie viel schon übersetzt ist.

Platzhalter wie `{name}` bleiben unverändert. Die Übersetzung muss nicht vollständig sein: Noch nicht übersetzte Zeilen einfach löschen, das Dashboard zeigt diese Texte dann auf Englisch. Die sichtbarsten Texte stehen in der Datei oben.

Zwei Grenzen: Die Texte unterscheiden nur Einzahl und Mehrzahl, und das Layout läuft nur von links nach rechts. Den Namen der installierten App und ihre Schnellzugriffe gibt es nur auf Deutsch und Englisch.

## Lizenz

[MIT](LICENSE)
