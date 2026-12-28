# Todo

Stand: 28.12.2026. Vorhandene Funktionen stehen in [feature.md](feature.md).

## Als Nächstes

- [ ] **HTTPS-Adresse mit gültigem Zertifikat einrichten:** Voraussetzung für Passkeys und App-Installation; das Passwort geht auch ohne. Im Node64-Gateway eine Domain mit gültigem Zertifikat auf das Dashboard leiten (siehe [README](../README.de.md)).
- [ ] **Login auf echten Geräten testen:** Bisher nur mit einem virtuellen Passkey geprüft.
- [ ] **Schalten mit echten Geräten testen:** Shelly, WLED und Tasmota sind bisher nur mit nachgestellten Geräten geprüft. Login einschalten, ein Gerät freigeben, „Name aus“ tippen.
- [ ] **Zugänge für die nächsten Funktionen:** API-Key von Open WebUI für „Fragen statt Namen merken“, Lesezugang zu einer Kamera und einem Stromzähler für „Kacheln mit Inhalt“ (siehe [feature.md](feature.md#geplant)).
- [ ] **Server-Neustart testen:** Prüfen, dass `homelab-home` nach einem Neustart ohne `host not found in upstream` hochfährt.

## Ideen, noch nicht entschieden

Nach Nutzen sortiert:

- [ ] **Ausfall aufs Handy melden:** Der Hinweis im Dashboard ist da; für Telegram oder n8n fehlt ein Zugang bzw. eine Webhook-Adresse.
- [ ] **Docker und Proxmox auslesen:** Container und VMs mit echtem Namen und Port übernehmen statt nur Ports zu raten. Braucht einen Lesezugang.
- [ ] **Eigene Regeln:** Namen und Gruppen für bestimmte Gerätenamen oder Titel festlegen, zum Beispiel alle Shellys.
- [ ] **Geräte aufwecken:** Knopf für Wake-on-LAN bei ausgeschalteten Rechnern.

## Erledigt

- [x] Englisch als zweite Sprache, README und Portainer-Anleitung auf Englisch (28.12.2026)
- [x] Eine Datei je Sprache, fehlende Texte erscheinen auf Englisch (28.12.2026)
- [x] `proxmox.lab` angelegt, Port 443 von Node64 im LAN dauerhaft geöffnet (`node64-port443-redirect.service` auf dem Node64-Rechner, 25.12.2026)
- [x] Namen im Intranet mit HTTPS und Vorschlag beim Bearbeiten (25.12.2026)
- [x] Suche und Node64 im Dashboard einstellbar, ohne Neustart (25.12.2026)
- [x] HTTPS mit selbst signiertem Zertifikat, neben HTTP (25.12.2026)
- [x] Mini-Kacheln als Einstellung (25.12.2026)
- [x] Netz-Logbuch mit „Seit deinem letzten Besuch“ und einer Meldung pro ausgefallenem Gerät (25.12.2026)
- [x] Schalten über die Suchzeile für Shelly, WLED und Tasmota (25.12.2026)
- [x] Komprimierte Auslieferung über nginx (25.12.2026)
- [x] Kacheln per Ziehen einem Tag oder einer Gruppe zuordnen (25.12.2026)
- [x] Symbol pro Dienst wählbar, Bedienung am Handy überarbeitet (25.12.2026)
- [x] Zugriff nur aus dem Heimnetz, keine Aufnahme durch Suchmaschinen (25.12.2026)
- [x] Login mit Passwort, wenn es kein HTTPS gibt (25.12.2026)
- [x] Login mit Passkey, ein- und ausschaltbar, mit automatischer Sperre (25.12.2026)
- [x] Tag, Nacht oder System (25.12.2026)
- [x] Umgezogene Dienste mit einem Klick anpassen (25.12.2026)
- [x] Hinweis bei ausgefallenen Favoriten, Erreichbarkeit der letzten 14 Tage (25.12.2026)
- [x] Geräte nach 30 Tagen ohne Antwort aus der Historie entfernen (25.12.2026)
- [x] Mehrere Dienste pro Port: geprüft, über „Hinzufügen“ lassen sich verschiedene Pfade getrennt speichern (25.12.2026)
- [x] Gemeinsame Sammlung auf dem Server mit täglicher Sicherung (25.12.2026)
- [x] Akzentfarbe wählbar (25.12.2026)
- [x] Schnellzugriff nach Nutzung, Pfeiltasten-Bedienung (25.12.2026)
- [x] Startseite als Quicklink-Dashboard: Dienste sofort oben, Suche mit Enter, neue Funde mit einem Klick (25.12.2026)
- [x] HTTP und HTTPS desselben Geräts zusammengefasst, ebenso dieselbe Seite auf weiteren Ports (25.12.2026)
- [x] Mehr Dienste erkannt, „Anmelden“ aus Namen entfernt, Symbolfarben korrigiert (25.12.2026)
- [x] nginx startet auch ohne erreichbaren Suchdienst (25.12.2026)
- [x] Projektübersicht in [PROJEKT.md](PROJEKT.md) (25.12.2026)
