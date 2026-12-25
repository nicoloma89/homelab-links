# Funktionen

Was home.lab heute kann. Offene Punkte und Ideen stehen in [todo.md](todo.md), Einrichtung und Betrieb in der [README](README.md).

## Sammlung

- Dienste mit Name, Adresse, Gruppe, Untergruppe, Beschreibung, Tags und Symbol speichern, bearbeiten und löschen
- Adressen ohne `http://` eingeben; das Schema wird ergänzt (lokal `http`, sonst `https`)
- Warnung, wenn dieselbe Adresse schon gespeichert ist
- Favoriten mit eigener Ansicht
- Kachel- oder Listenansicht, die Auswahl bleibt gespeichert
- Änderungen erscheinen auch in anderen offenen Tabs desselben Browsers

## Suchen und Filtern

- Suche über Name, Adresse, Gruppe, Untergruppe, Beschreibung, Tags, Gerätename und Art
- Mehrere Suchwörter gleichzeitig, alle müssen vorkommen
- Taste `/` springt ins Suchfeld
- Gruppe, Untergruppe und Tag lassen sich kombinieren
- Suche in der Übersicht zeigt auch noch nicht gespeicherte Funde

## Netzwerksuche

- Automatische Suche auf dem Server, standardmäßig alle fünf Minuten, auch bei geschlossenem Dashboard
- Sofortige Suche über „Jetzt suchen“ mit Fortschrittsanzeige
- Netz, Ports, Intervall, Zeitlimit und DNS-Server einstellbar
- Nur private IPv4-Netze mit höchstens 1024 Adressen und höchstens 64 Ports
- Ein Fund zählt nur, wenn wirklich eine HTTP-Antwort kommt
- Selbst signierte Zertifikate werden bei der Suche akzeptiert, Anmeldedaten nie gesendet
- Gerätenamen über DNS
- Geräte, die gerade fehlen, behalten ihre Historie (zuerst und zuletzt gesehen)

## Erkennung

Vorschläge für Name, Symbol, Gruppe und Tags bei:

- **Smart Home:** ESPHome, Tasmota, ESP Easy, WLED, Shelly, Home Assistant
- **Kameras:** Frigate und Geräte mit „cam“ im Namen
- **Netzwerk:** FRITZ!Box, Pi-hole, Nginx Proxy Manager
- **Infrastruktur:** Portainer, Proxmox, OpenMediaVault, Open WebUI
- **Anwendungen:** Paperless, Nextcloud, Preismonitor

Unbekannte Weboberflächen erscheinen mit Seitentitel oder Gerätename.

## Entdecken

- Neue Funde stehen zuerst, gespeicherte sind markiert
- Fund öffnen, mit einem Klick hinzufügen oder ausblenden
- Ausgeblendete Funde anzeigen und wieder einblenden
- Seiten mit Fehlern (außer Login-Seiten) werden nicht vorgeschlagen

## Sichern und Umziehen

- Export der Sammlung als JSON
- Import mit Rückfrage; ersetzt die vorhandene Sammlung (höchstens 2 MB und 2000 Dienste)
- Zurücksetzen auf die Startsammlung aus `discovered.json`

## App und Offline

- Installierbar als App auf Android über eine vertrauenswürdige HTTPS-Adresse
- App-Schnellzugriffe für Favoriten und Entdecken
- Offline startet das Dashboard mit der gespeicherten Sammlung (nach einem Besuch über HTTPS)
- Hinweisleiste, wenn keine Verbindung besteht

## Betrieb und Sicherheit

- Start mit Docker Compose oder direkt mit Python, ohne zusätzliche Pakete
- nginx startet auch, wenn der Suchdienst noch nicht bereit ist
- Der Suchdienst läuft mit schreibgeschütztem Dateisystem, ohne Zusatzrechte und ohne veröffentlichten Port
- Fremde Webseiten können keine Suche auslösen

## Bewusste Grenzen

- Kein Login: nur für das LAN gedacht
- Die Sammlung liegt im Browser und wird nicht zwischen Geräten abgeglichen
- Keine vollständige Portsuche und keine Live-Überwachung
