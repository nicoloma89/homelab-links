# Funktionen

Was home.lab heute kann und was als Nächstes [geplant](#geplant) ist. Offene Punkte und kleinere Ideen stehen in [todo.md](todo.md), Einrichtung und Betrieb in der [README](../README.de.md).

## Startseite

- Alle gespeicherten Dienste als Kacheln, ein Klick öffnet die Anwendung
- Lostippen und Enter drücken öffnet den ersten Treffer; Treffer im Namen stehen vorn
- **Schnellzugriff** ganz oben: zuerst Dienste mit Stern, danach die am häufigsten geöffneten (bis zu acht Plätze)
- Klicks verlieren nach 30 Tagen die Hälfte ihres Gewichts; was du nicht mehr brauchst, rutscht von selbst nach hinten
- Jeder Dienst bleibt zusätzlich an seinem festen Platz in der Gruppe
- Pfeiltasten wandern von der Suche durch die Kacheln, Enter öffnet
- Die neuesten Funde aus dem Netz direkt darunter, mit einem Klick übernommen

## Sammlung

- Dienste mit Name, Adresse, Gruppe, Untergruppe, Beschreibung, Tags und Symbol speichern, bearbeiten und löschen
- Symbol aus einer Auswahl oder als eigenes Emoji
- Adressen ohne `http://` eingeben; das Schema wird ergänzt (lokal `http`, sonst `https`)
- Warnung, wenn dieselbe Adresse schon gespeichert ist
- Kachel auf einen Tag oder eine Gruppe ziehen, auch bei neuen Funden (werden dabei gespeichert); neue Tags entstehen beim Ablegen, mit „Rückgängig“
- Favoriten mit eigener Ansicht
- Klickzähler in den Einstellungen zurücksetzen
- Kachel- oder Listenansicht, die Auswahl bleibt gespeichert
- Kacheln in normaler Größe oder als kleine Quadrate („Mini“), je Gerät
- Liegt auf dem Server: Handy und PC zeigen dieselben Dienste, Sterne, Klicks und ausgeblendeten Funde
- Gleichzeitige Änderungen auf mehreren Geräten bleiben erhalten; ändern zwei denselben Dienst, gilt die letzte Änderung
- Vorhandene Sammlungen aus Browsern werden beim ersten Öffnen einmalig zusammengeführt
- Tag- und Nachtansicht oder automatisch nach Gerät
- Farbe des Dashboards wählbar, je Gerät
- Deutsch oder Englisch, automatisch nach Browser oder je Gerät festgelegt; auch „flur an“ und „hall on“ funktionieren in beiden Sprachen

## Namen im Intranet

- Lesbare Adressen wie `frigate.lab` statt IP und Port, angelegt über Node64 (DNS64 und PROXY64)
- Vorschlag beim Bearbeiten eines Dienstes, mit einem Klick übernommen
- Dienste mit HTTPS wie Proxmox behalten es, bei Bedarf mit selbst signiertem Zertifikat aus Node64
- Aktiv, sobald der Zugang zu Node64 in den Einstellungen oder in `.env` steht
- Nur hinter einer Zugriffsliste für das LAN; vorhandene Einträge werden nie überschrieben

## Suchen und Filtern

- Suche über Name, Adresse, Gruppe, Untergruppe, Beschreibung, Tags, Gerätename und Art
- Mehrere Suchwörter gleichzeitig, alle müssen vorkommen
- Taste `/` springt ins Suchfeld
- Gruppe, Untergruppe und Tag lassen sich kombinieren
- Suche in der Übersicht zeigt auch noch nicht gespeicherte Funde
- Escape leert die Suche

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

- **Smart Home:** Kostal, ESPHome, Tasmota, ESP Easy, WLED, Shelly, Home Assistant
- **Kameras:** Frigate, Reolink und Geräte mit „cam“ im Namen
- **Netzwerk:** FRITZ!Box und Repeater, Pi-hole, Nginx Proxy Manager
- **Infrastruktur:** Portainer, Proxmox, Proxmox Backup, OpenMediaVault, TrueNAS, Coolify, Grafana, Prometheus, Open WebUI
- **Anwendungen:** Paperless, Nextcloud, Preismonitor, Metabase, Vaultwarden, Baserow

Unbekannte Weboberflächen erscheinen mit Seitentitel oder Gerätename. Aus „Anmelden - Meine App“ wird „Meine App“, eingeordnet unter „Anwendungen“.

## Schalten über die Suche

- „flur aus“ tippen, Enter: schaltet Shelly, WLED und Tasmota direkt im LAN, ohne Cloud
- Vor dem Enter steht da, was passiert; danach gibt es „Rückgängig“
- Nur bei eingeschaltetem Login und nur Geräte, die einzeln freigegeben sind
- Heißt ein Dienst wie die Eingabe, öffnet Enter weiterhin den Dienst

## Entdecken

- Noch nicht gespeicherte Funde, nach Gruppen sortiert
- Fund öffnen, mit einem Klick hinzufügen oder ausblenden
- Ganze Gruppe auf einmal hinzufügen, mit „Rückgängig“
- Ein Gerät mit HTTP und HTTPS erscheint nur einmal, ebenso dieselbe Seite auf Port 80 und einem weiteren Port
- Ausgeblendete Funde anzeigen und wieder einblenden
- Seiten mit Fehlern (außer Login-Seiten) werden nicht vorgeschlagen

## Überblick behalten

- **Netz-Logbuch:** Neue, ausgefallene, zurückgekehrte, umgezogene und umbenannte Geräte in ganzen Sätzen, die letzten 200 Einträge
- **Seit deinem letzten Besuch:** eine Zeile auf der Startseite, nur wenn sich etwas geändert hat
- **Eine Ursache statt vieler Ausfälle:** Schweigt ein ganzes Gerät, gibt es eine Meldung mit der Zahl der betroffenen Dienste; ab fünf Geräten gleichzeitig nur noch eine für alle
- Als Ausfall zählt erst, was bei zwei Suchen nacheinander fehlt; ein nur vermuteter Umzug steht als Vermutung da
- **Umgezogene Dienste:** Antwortet ein gespeicherter Dienst nicht mehr, wird aber eindeutig unter neuer Adresse gefunden, passt ein Klick den Link an, mit „Rückgängig“
- **Ausgefallene Favoriten:** Hinweis auf der Startseite mit dem Zeitpunkt der letzten Antwort
- **Verlauf:** Erreichbarkeit der letzten 14 Tage beim Bearbeiten eines Dienstes und als Tooltip am Status
- Geräte, die 30 Tage nicht antworten, verschwinden aus der Historie

## Einstellungen ohne Neustart

- Suchnetz, Abstand, DNS-Server für Gerätenamen und Ports direkt im Dashboard ändern
- Zugang zu Node64 eintragen; gespeichert wird erst, wenn die Verbindung klappt
- Ein Klick stellt die Werte aus der Server-Konfiguration wieder her
- Ist ein Passkey oder Passwort eingerichtet, braucht jede Änderung eine Anmeldung

## Login

- In den Einstellungen ein- und ausschaltbar, anfangs aus
- Über HTTPS mit gültigem Zertifikat per Passkey: PIN, Finger oder Gesicht statt Passwort
- Sonst mit einem Passwort; nach fünf falschen Versuchen 15 Minuten Pause
- Automatische Sperre nach einstellbarer Zeit ohne Bedienung, dazu ein Knopf für sofort
- Mehrere Passkeys, einzeln entfernbar
- Gesperrt gibt der Server weder Links noch Suchergebnisse heraus, und im Browser bleibt keine Offline-Kopie
- Notausgang auf dem Server, falls Passkey oder Passwort verloren gehen

## Sichern und Umziehen

- Tägliche Sicherung auf dem Server, die letzten 14 Änderungstage bleiben erhalten
- Export der Sammlung als JSON
- Import mit Rückfrage; ersetzt die vorhandene Sammlung (höchstens 2 MB und 2000 Dienste)
- Zurücksetzen auf die Startsammlung aus `discovered.json`

## App und Offline

- Installierbar als App auf Android über eine vertrauenswürdige HTTPS-Adresse
- App-Schnellzugriffe für Favoriten und Entdecken
- Offline startet das Dashboard mit der gespeicherten Sammlung (nach einem Besuch über HTTPS)
- Hinweisleiste, wenn keine Verbindung besteht

## Betrieb und Sicherheit

- HTTPS mit selbst signiertem Zertifikat ohne weitere Einrichtung, HTTP bleibt daneben erreichbar
- Start mit Docker Compose oder direkt mit Python, ohne zusätzliche Pakete
- nginx startet auch, wenn der Suchdienst noch nicht bereit ist
- Der Suchdienst läuft mit schreibgeschütztem Dateisystem, ohne Zusatzrechte und ohne veröffentlichten Port
- Antwortet nur Geräten im Heimnetz, auch bei einer versehentlichen Portfreigabe
- Suchmaschinen dürfen die Seite nicht aufnehmen
- Fremde Webseiten können weder die Sammlung lesen oder ändern noch eine Suche auslösen; unbekannte Hostnamen weist der Server ab

## Bewusste Grenzen

- Ohne eingeschalteten Login kann jeder im LAN die Sammlung sehen und ändern
- Der Login schützt das Dashboard, nicht die verlinkten Dienste
- Kein Offline-Zugriff, solange der Login an ist
- Ändern geht nur mit Verbindung zum Server; offline sind die Links lesbar
- Keine vollständige Portsuche und keine Live-Überwachung

## Geplant

**Noch nicht gebaut.** home.lab beobachtet das Netz ohnehin alle paar Minuten. Die neuen Funktionen machen daraus Antworten statt nur Links. Reihenfolge nach Nutzen und Aufwand.

### 1. Fragen statt Namen merken

Beantwortet: Wo ging das noch mal?

- „Wo lade ich Rechnungen hoch?“ führt zu Paperless
- Unbekannte Funde bekommen einen Vorschlag für Name, Gruppe und Tags, den du annimmst oder verwirfst
- Antworten verweisen nur auf Dienste, die es in deiner Sammlung oder im Netz wirklich gibt
- Fällt die KI aus, funktioniert die normale Suche weiter

**Voraussetzung:** ein API-Key für Open WebUI. Mit einem lokalen Modell verlassen keine Daten dein Netz.

### 2. Kacheln mit Inhalt

Beantwortet: Muss ich die Anwendung überhaupt öffnen?

- Das Wichtigste direkt auf der Kachel: Standbild der Kamera, aktuelle Leistung in Watt, Zahl neuer Dokumente
- Je Dienst einzeln einschaltbar, sonst bleibt die Kachel wie heute
- Mit Zeitpunkt der Abfrage, veraltete Werte sind als solche erkennbar

**Voraussetzung:** ein Login und je Anwendung ein eigener Lesezugang, der nur auf dem Server liegt. Los geht es mit einer Kamera und einem Stromzähler.
