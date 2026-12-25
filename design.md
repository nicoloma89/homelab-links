# Design

Beschreibt die bestehende Gestaltung von home.lab, damit neue Teile dazu passen. Maßgeblich ist der Code in [styles.css](styles.css) und [app.js](app.js).

## Leitgedanken

- **Schnell zum Dienst:** Suche, Gruppen und Favoriten führen ohne Umweg zum Link.
- **Name vor Adresse:** Der Name steht vorn. IP und Port bleiben sichtbar, treten aber zurück.
- **Ehrlicher Status:** Es wird nur „Erreichbar“ angezeigt, was die letzte Suche bestätigt hat.
- **Ruhig und dunkel:** Mint ist der einzige Akzent und steht für Aktionen, Auswahl und Neues.
- **Ohne Abhängigkeiten:** Reines HTML, CSS und JavaScript, ohne Framework, Build-Schritt oder externe Schriften.

## Farben

Es gibt nur ein dunkles Farbschema. Die Grundfarben sind CSS-Variablen in `:root`.

| Variable | Wert | Verwendung |
| --- | --- | --- |
| `--bg` | `#101513` | Seitenhintergrund, App-Farbe |
| `--sidebar` | `#141a17` | Seitenleiste |
| `--panel` | `#19201c` | Karten und Flächen |
| `--panel-hover` | `#1e2822` | Karte unter dem Mauszeiger |
| `--line` | `#2a342d` | Rahmen und Trennlinien |
| `--text` | `#f1f5f2` | Haupttext |
| `--muted` | `#a0afa5` | Nebentext |
| `--dim` | `#7c9082` | Hinweise und Metadaten |
| `--mint` | `#b5f4ce` | Akzent, Hauptknöpfe, Fokusrahmen |
| `--mint-text` | `#152b1d` | Text auf Mint |

Die Symbolfläche eines Dienstes richtet sich nach seinem Namen (`tone()` in `app.js`):

| Ton | Dienste |
| --- | --- |
| Bernstein | Paperless, Dokumente |
| Blau | Portainer, Docker, Proxmox, PBS |
| Violett | n8n, KI |
| Rosé | Kameras, Frigate |
| Grün | Alles andere |

## Schrift

- **Text:** Inter, falls installiert, sonst die Systemschrift.
- **Adressen und Netze:** Monospace, damit IPs und Ports gut lesbar sind.
- **Größen:** Text meist `.875rem`, Metadaten `.75rem`, Kartentitel `.9375rem`, Seitentitel `2` bis `2.7rem`.

## Formen und Symbole

- Eckenradius: `14px` für große Flächen (`--radius`), `12px` für Karten, `8px` für Knöpfe, `4–5px` für kleine Marken.
- Tiefe entsteht durch Flächenfarbe und 1px-Rahmen. Karten heben sich beim Überfahren um 2px.
- Symbole sind Linien-SVGs mit Strichstärke `1.7`, definiert in `ICONS`. Bekannte Emojis werden durch ein solches Symbol ersetzt, andere direkt angezeigt.

## Aufbau der Oberfläche

1. **Seitenleiste:** Übersicht, Entdecken, Favoriten, eigene Bereiche, Suchnetz und Einstellungen.
2. **Kennzahlen:** gespeicherte Dienste, Weboberflächen im Netz, neue Funde.
3. **Entdeckungs-Banner:** Stand der Suche mit Fortschritt, „Funde ansehen“ und „Jetzt suchen“.
4. **Dienste:** Suchfeld, Filter für Gruppe, Untergruppe und Tag, darunter Kacheln oder Liste.

**Dienstkarte:** Symbol, Name, Gruppe/Untergruppe, optionale Beschreibung, Adresse, Status und Tags. Rechts oben liegen Stern und Menü **⋯**. Ein Klick auf die Karte öffnet den Dienst in einem neuen Tab.

**Fund:** Zeile mit Name, Art, Adresse, Gerätename und Status sowie „Öffnen“, „Hinzufügen“ und Ausblenden.

## Statusanzeigen

| Text | Bedeutung |
| --- | --- |
| Erreichbar | Bei der letzten Suche gefunden |
| Zuletzt erreichbar | Gefunden, aber die letzte Suche liegt mehr als zwei Intervalle zurück |
| Nicht erreichbar | Früher gefunden, bei der letzten Suche nicht |
| Nicht gefunden | Im Suchnetz und auf einem geprüften Port, aber nie gefunden |
| HTTP 4xx/5xx | Antwortet, aber mit einem Fehler |
| Nicht geprüft | Keine Suche vorhanden oder außerhalb von Suchnetz und Ports |
| Scan-Datei | Suchdienst nicht verbunden, Daten stammen aus `discovered.json` |

Der Status steht immer auch als Text da, nie nur als Farbe.

## Bildschirmgrößen

| Breite | Verhalten |
| --- | --- |
| ab 1650px | Vier Karten pro Reihe |
| bis 1190px | Schmalere Seitenleiste, zwei Karten pro Reihe |
| bis 960px | Banner ohne Radar, Listenansicht ohne Status |
| bis 700px | Seitenleiste wird zur Navigation oben, Bereiche nur noch als Filter |
| bis 360px | Eine Karte pro Reihe |

## Barrierefreiheit

- Sichtbarer Mint-Rahmen bei Tastaturbedienung und ein Sprunglink zum Inhalt.
- Symbolknöpfe haben ein `aria-label`, Umschalter ein `aria-pressed`.
- Bei „Bewegung reduzieren“ entfallen Animationen und Übergänge.

## Sprache

Deutsch, Du-Form, kurze Sätze. Fehlermeldungen sagen, was zu tun ist, zum Beispiel „Bitte eine Adresse eingeben.“

## Regeln für Änderungen

- Vorhandene Variablen verwenden, bevor eine neue Farbe dazukommt.
- Mint sparsam einsetzen, höchstens ein gefüllter Hauptknopf pro Bereich (Ausnahme: Fundliste).
- Gerätenamen und importierte Texte nur mit `textContent` einsetzen, nie mit `innerHTML`.
- Neue Ansichten bei 360, 700, 960 und 1190px prüfen.
