# home.lab

Lokales Dashboard für Dienste, Projekte und Geräte. IPs, Ports und URLs werden als benannte Links gespeichert; eine regelmäßige LAN-Suche findet neue Weboberflächen, die sich mit einem Klick übernehmen lassen.

## Starten

```sh
cp .env.example .env
# DISCOVERY_NETWORK in .env an dein LAN anpassen.
./start.sh
```

Die persönliche Startsammlung liegt optional in `discovered.json`. `start.sh` legt beim ersten Start eine leere Datei aus `discovered.example.json` an. `.env`, `discovered.json`, Scanner-Historie und Zertifikate werden nicht ins Repository übernommen.

```sh
./start.sh
```

Mit Docker startet das Dashboard auf Port 80, zusammen mit dem Suchdienst:

- Im Browser: `http://<IP-des-Servers>`
- Optional `home.lab` im lokalen DNS auf die IP dieses Servers zeigen lassen.

Ohne Docker startet dasselbe Dashboard inklusive Suchdienst mit Python 3 auf Port 8765. Es werden keine Python-Pakete benötigt:

```sh
python3 -B server.py --port 8765
```

Bei Änderungen an Dateien oder Konfiguration:

```sh
docker compose up -d --force-recreate
```

## Wiederfinden und hinzufügen

- Die Suche berücksichtigt Namen, Beschreibung, Stichwörter, Gruppe, IP, Port und URL. Auf der Übersicht werden bei einer Suche auch noch nicht gespeicherte Funde angezeigt.
- Unter **Entdecken** stehen neue Weboberflächen zuerst. **Öffnen** testet den Link im eigenen Browser, **Hinzufügen** übernimmt ihn sofort. Mit dem Kreuz lässt sich ein Fund ausblenden; die Einstellungen können ihn wieder einblenden.
- Über **⋯** lassen sich Name, Adresse, Gruppe, Beschreibung, Stichwörter und Symbol bearbeiten. Beispiel: Name `Frigate`, Stichwörter `Cam, Kamera, Video, Laden`.
- Sterne markieren Favoriten. Kacheln und Listenansicht stehen zur Auswahl.
- Die Sammlung liegt weiterhin im Local Storage des jeweiligen Browsers, unter dem bisherigen Schlüssel `homelab-links-v4`. Vorhandene v1–v3-Sammlungen werden ebenfalls gelesen. Auch eine absichtlich leere Sammlung bleibt leer.
- Die Einstellungen bieten JSON-Export und -Import, einschließlich Untergruppen, Beschreibungen, Tags und Favoriten. Unterschiedliche Browser oder unterschiedliche Dashboard-Adressen verwenden getrennte Sammlungen.

## Gruppen, Untergruppen und Tags

Jeder Dienst kann eine frei benannte **Gruppe**, eine **Untergruppe** und mehrere **Tags** bekommen. Beispiel: `Geschäftlich → Kameras → Frigate`, mit den Tags `Cam, Video, Laden`.

- Über **⋯** an einer Karte Gruppe, Untergruppe und Tags bearbeiten. Neue Namen lassen sich direkt eingeben; bestehende Namen werden vorgeschlagen.
- Die Sammlung wird nach Gruppe und Untergruppe dargestellt. Die Seitenleiste zeigt die Untergruppen der ausgewählten Gruppe.
- Gruppen-, Untergruppen- und Tag-Filter lassen sich kombinieren. Tags sind sowohl auf Karten als auch in der Filterleiste anklickbar.
- Tags mit Komma trennen; Begriffe wie `Smart Home` bleiben mit Komma als einzelner Tag erhalten. Ältere Stichwortlisten ohne Komma werden weiterhin unterstützt.
- Untergruppen und Tags bleiben beim Speichern, Export und Import erhalten. Bestehende Sammlungen bleiben nutzbar.

## Als App auf Android installieren

Das Dashboard enthält ein Web-App-Manifest, App-Icons in 192 und 512 Pixeln, einen Service Worker und einen Installationsknopf. Es startet als eigenständige App ohne Chrome-Adressleiste; Favoriten und Gerätesuche sind als App-Schnellzugriffe verfügbar.

1. Das Dashboard in Chrome über eine **vertrauenswürdige HTTPS-Adresse** öffnen.
2. **App installieren** antippen, sobald Chrome den Knopf freigibt. Alternativ im Chrome-Menü **App installieren** bzw. **Zum Startbildschirm hinzufügen** verwenden.
3. Die installierte App über ihr home.lab-Icon öffnen.

`http://<LAN-IP>` reicht nicht für die automatische PWA-Installation und Service Worker. HTTPS ist auch ausschließlich im LAN möglich: eigene Subdomain im lokalen DNS auf den Server zeigen lassen, Zertifikat per DNS-01-Prüfung ausstellen, Zugriff im Webserver auf das LAN begrenzen. Dafür sind weder öffentliche A/AAAA-Einträge für die App noch Router-Portfreigaben nötig.

Offline bleibt die im Browser gespeicherte Sammlung verfügbar. LAN-Geräte und deren Weboberflächen benötigen weiterhin eine Netzwerkverbindung. Der Service Worker speichert nur die App-Dateien; API-Antworten, persönliche Startkonfiguration und Scannergebnisse werden nicht zwischengespeichert. Aktuelle Erreichbarkeit wird offline ausdrücklich nicht behauptet.

Bei einem Wechsel von einer IP-Adresse zur HTTPS-Domain verwendet der Browser einen anderen Speicherbereich. Eine vorhandene Sammlung vorher über JSON exportieren und unter der neuen Adresse importieren.

### HTTPS ausschließlich im LAN über Node64 / PROXY64

Der bestehende Node64-Proxy übernimmt HTTPS. Die Auflösung und Weiterleitung sind getrennt:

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

## Automatische Netzwerksuche

Der Suchdienst läuft auch bei geschlossenem Dashboard. Standard: `192.168.1.0/24`, alle fünf Minuten. Er prüft konfigurierte TCP-Ports parallel mit begrenzten Zeitlimits. Ein offener Port zählt erst mit einer tatsächlichen HTTP-Antwort als Web-Endpunkt. Dazu werden Seitentitel und, soweit verfügbar, DNS-Gerätenamen ausgewertet. Bekannte Gerätefamilien wie ESPHome, Tasmota, Shelly und WLED sowie Dienste wie Frigate, Paperless, Proxmox und Preismonitor erhalten passende Vorschläge. Unbekannte HTTP-Oberflächen werden ebenfalls gefunden.

Projektmerkmale der jeweiligen Webseite haben Vorrang vor dem Namen des Servers: Ein Preismonitor auf einem Host namens `portainerbussines` bleibt dadurch ein Preismonitor. Namen sind Vorschläge und können jederzeit geändert werden.

- Die Suche umfasst die konfigurierten Web-Ports, **keinen vollständigen Scan aller 65.535 Ports**. Die Standardliste enthält unter anderem 80, 443, 81, 3000, 5000, 5678, 8000, 8006, 8007, 8070, 8080, 8090, 8123, 8443, 8971 und 9443.
- 404- und Serverfehler werden für den Status vorhandener Links berücksichtigt, aber nicht als neue nutzbare Oberfläche vorgeschlagen. Login-Seiten (401/403) bleiben sichtbar.
- Die Suchergebnisse werden nach einem abgeschlossenen Scan aktualisiert. Der Status bezeichnet die letzte Prüfung von Host und Port; er ist keine dauerhafte Live-Messung und bestätigt nicht jeden später manuell geänderten Unterpfad.
- Bis zu drei Weiterleitungen werden innerhalb desselben Endpunkts verfolgt. Bekannte Unterpfade aus `discovered.json` dienen als Hinweise. Weiterleitungen auf andere Hosts werden nicht abgerufen.
- Selbst signierte HTTPS-Zertifikate werden für die Erkennung akzeptiert; die Prüfung im eigenen Browser bleibt unverändert. Es werden keine Anmeldedaten gesendet.
- Vorübergehend nicht erreichbare Geräte behalten ihre Historie mit `firstSeen` und `lastSeen`. Nur erreichbare Geräte erscheinen als Vorschläge.
- Scanner-Historie: Docker-Volume `discovery-data`, ohne Docker `.data/discovery.json`. Die bisherige `discovered.json` bleibt eine Hinweisdatei; ein bloßer statischer Webserver zeigt diese ausdrücklich als nicht live geprüfte Scan-Datei an.

### Konfiguration

Eine `.env` neben `docker-compose.yml` kann beispielsweise enthalten:

```dotenv
DISCOVERY_NETWORK=192.168.1.0/24
DISCOVERY_INTERVAL=300
DISCOVERY_TIMEOUT=0.4
DISCOVERY_PORTS=80,443,81,3000,5000,5678,8000,8006,8007,8070,8080,8090,8123,8443,8971,9443
DISCOVERY_DNS=192.168.1.116,192.168.1.1
```

`DISCOVERY_NETWORK` akzeptiert ein privates IPv4-Netz mit maximal 1024 Adressen. `DISCOVERY_INTERVAL` beträgt mindestens 60 Sekunden. Es können maximal 64 Ports angegeben werden. Nach einer Änderung die Container neu erstellen. Die gleichen Umgebungsvariablen funktionieren beim direkten Python-Start; `python3 server.py --help` zeigt außerdem die CLI-Optionen.

Einmal manuell scannen und die Hinweisdatei aktualisieren:

```sh
./scan-ports.sh
# Oder ein anderes Netz und eine andere Ausgabedatei:
./scan-ports.sh --network 192.168.1.0/24 --output /tmp/scan.json
```

Das Dashboard verwendet `/api/discovery` für Ergebnisse und `/api/scan` zum Anstoßen einer Suche. Gleichzeitige Scans werden zusammengefasst. Nginx gibt die API intern an den Python-Dienst weiter; der Suchdienst benötigt keine veröffentlichten Docker-Ports oder privilegierten Netzwerkzugriff.

## Prüfen

```sh
python3 -m unittest -v test_server
node --check app.js
docker compose config -q
```

Die Regressionstests prüfen unter anderem unbekannte ESPs, mehrere Projekte auf einem Host, HTTP-Weiterleitungen, DNS-Komprimierung, das Verhalten bei Geräteausfällen und die API.
