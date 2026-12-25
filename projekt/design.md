# Design

Beschreibt die bestehende Gestaltung von home.lab, damit neue Teile dazu passen. Maßgeblich ist der Code in [styles.css](../web/styles.css) und [app.js](../web/app.js).

## Leitgedanken

- **Die Startseite ist die Sammlung:** Dienste stehen sofort oben, ohne Kennzahlen oder Banner davor. Ein Klick oder Name tippen und Enter öffnet die Anwendung.
- **Name vor Adresse:** Der Name steht vorn. IP und Port bleiben sichtbar, treten aber zurück.
- **Ehrlicher Status:** Es wird nur „Erreichbar“ angezeigt, was die letzte Suche bestätigt hat.
- **Ruhig, bei Tag und Nacht:** Die gewählte Akzentfarbe (Standard: Mint) ist der einzige Akzent und steht für Aktionen, Auswahl und Neues.
- **Ohne Abhängigkeiten:** Reines HTML, CSS und JavaScript, ohne Framework, Build-Schritt oder externe Schriften.

## Farben

Es gibt eine Tag- und eine Nachtansicht. „System“ (Standard) folgt dem Gerät, „Tag“ und „Nacht“ setzen `data-theme` am `html`-Element. Jede Farbe steht als `light-dark(Tagwert, Nachtwert)` im Stylesheet; neue Farben brauchen immer beide Werte. Text soll in beiden Ansichten mindestens 4,5:1 Kontrast haben.

Dazu kommt eine wählbare Akzentfarbe: Mint (Standard), Blau, Türkis, Violett, Rosé, Orange, Gelb, Grau oder eine eigene Farbe.

Alle getönten Farben stehen in `styles.css` als `oklch(Helligkeit calc(Sättigung * var(--tint)) var(--hue))`. Die Auswahl ändert nur Farbton (`--hue`) und Sättigung (`--tint`). Die Helligkeit gibt das Stylesheet vor, dadurch bleibt Text lesbar. Nur die Akzentfarbe selbst ist außerhalb von Mint etwas dunkler und kräftiger (`--accent-l`, `--accent-c`). Neue Farben deshalb in derselben Form anlegen, nicht als festen Hexwert.

Fest bleiben Farben mit Bedeutung: Status, Warnungen, Fehler und die Symbolflächen für Dokumente, Server, KI und Kameras.

Nachtwerte in der Standardfarbe Mint:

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
| `--mint-text` | `#152b1d` | Text auf der Akzentfarbe |

Die Symbolfläche eines Dienstes richtet sich nach seinem Namen (`tone()` in `app.js`):

| Ton | Dienste |
| --- | --- |
| Bernstein | Paperless, Dokumente |
| Blau | Portainer, Docker, Proxmox, PBS |
| Violett | n8n, KI |
| Rosé | Gruppe Kameras, Frigate |
| Akzentfarbe | Alles andere |

## Schrift

- **Text:** Inter, falls installiert, sonst die Systemschrift.
- **Adressen und Netze:** Monospace, damit IPs und Ports gut lesbar sind.
- **Größen:** Text meist `.875rem`, Metadaten `.75rem`, Kartentitel `.9375rem`, Abschnittstitel `1.1875rem`.

## Formen und Symbole

- Eckenradius: `14px` für große Flächen (`--radius`), `12px` für Karten, `8px` für Knöpfe, `4–5px` für kleine Marken.
- Tiefe entsteht durch Flächenfarbe und 1px-Rahmen. Neue Funde haben einen gestrichelten Rahmen, gespeicherte Dienste einen durchgezogenen.
- Symbole sind Linien-SVGs mit Strichstärke `1.7`, definiert in `ICONS`. Welche davon im Editor zur Wahl stehen, legt `SYMBOLS` fest.
- Gespeichert wird das Symbol im Feld `emoji`: `icon:<Name>` für ein Liniensymbol, sonst ein Emoji. Bekannte Emojis aus der Suche werden durch ein Liniensymbol ersetzt (`EMOJI_ICONS`). Ein selbst gewähltes Emoji bleibt dank vorangestelltem `=` ein Emoji.

## Aufbau der Oberfläche

1. **Suchzeile:** bleibt beim Scrollen oben. Am PC ist sie beim Öffnen schon aktiv; Enter öffnet den ersten Treffer, Escape leert sie.
2. **Filter:** Gruppen immer sichtbar, Tags auf Knopfdruck.
3. **Schnellzugriff:** Sterne zuerst, danach oft geöffnete Dienste. Neu sortiert wird erst bei der Rückkehr auf die Seite, damit keine Kachel unter dem Mauszeiger verrutscht.
4. **Dienste nach Gruppe:** mit festen Plätzen, unabhängig von der Nutzung.
5. **Neu im Netzwerk:** die acht neuesten Funde, der Rest unter „Entdecken“.

Links liegt die Seitenleiste mit Übersicht, Entdecken, Favoriten, Bereichen und Einstellungen. Am Handy liegen Übersicht, Entdecken, Favoriten und Einstellungen in einer festen Leiste am unteren Rand.

**Kachel:** Symbol, Name, Status und Adresse. Im Suchnetz steht nur der veränderliche Teil der IP-Adresse (`.39:8000`), die volle Adresse folgt im Tooltip. Die ganze Kachel öffnet den Dienst in einem neuen Tab. Rechts liegen Stern und **⋯**, bei neuen Funden Ausblenden und **+**.

**Mini-Kachel:** 68px großes Quadrat mit Symbol, Name in höchstens zwei Zeilen und Statuspunkt, gesetzt über `data-tiles=mini` am `html`-Element. Adresse und Statustext stehen im Tooltip. Stern und **⋯** erscheinen beim Zeigen oder per Tastatur links und rechts vom Symbol; auf Touch-Geräten entfallen sie, bearbeitet wird dort in der Listenansicht. Neue Funde behalten die normale Größe, weil man zum Übernehmen Adresse und Knöpfe braucht.

**Listenansicht:** zeigt zusätzlich Gruppe, Untergruppe und Tags.

**Schalten:** Endet die Suche auf „an“, „ein“ oder „aus“ und passt ein freigegebenes Gerät, steht die Aktion als Zeile über den Treffern. Die erste ist in der Akzentfarbe umrandet und trägt „Enter“.

**Hinzufügen ohne Rückfrage:** Ein Klick übernimmt den Vorschlag, die Meldung bietet danach „Anpassen“ oder „Rückgängig“.

**Ziehen und Ablegen:** Beim Ziehen einer Kachel erscheint eine Ablage mit allen Tags, „Neuer Tag“ und den Gruppen. Sie öffnet sich in der Bildschirmhälfte, in der der Mauszeiger gerade nicht ist. Ziele sind gestrichelt, bereits gesetzte Tags durchgezogen, das Ziel unter dem Mauszeiger ist in der Akzentfarbe gefüllt. Auch die Filter und die Bereiche links nehmen Kacheln an.

**Hinweise:** Über den Diensten stehen nur Meldungen, die etwas zu tun geben: ein umgezogener Dienst oder ein ausgefallener Favorit. Schweigt ein ganzes Gerät, steht dort ein Hinweis für alle seine Dienste. Darüber liegt bei Änderungen im Netz eine neutrale Zeile „Seit deinem letzten Besuch“, die ins Logbuch führt. Jeder Hinweis lässt sich schließen.

**Sperrbildschirm:** Zeigt nur Schloss, einen Satz und die Anmeldung: Passkey-Knopf, Passwortfeld oder beides. Beim Sperren lädt die Seite neu, damit keine Namen oder Adressen darin zurückbleiben.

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

In Kacheln steht für „Erreichbar“ nur ein grüner Punkt, der Text folgt im Tooltip und für Screenreader. Jede Abweichung steht sichtbar als Text da. Ausnahmen: Mini-Kacheln zeigen nur den farbigen Punkt. Ist der Suchdienst gar nicht verbunden, steht das einmal oben als Hinweis statt in jeder Kachel.

## Bildschirmgrößen

| Breite | Verhalten |
| --- | --- |
| alle | So viele Kacheln pro Reihe, wie mit mindestens 235px passen |
| bis 1190px | Schmalere Seitenleiste, ohne Enter-Hinweis |
| bis 960px | Listenansicht ohne Status |
| bis 700px | Navigation fest am unteren Rand, Bereiche nur noch als Filter, eine Kachel pro Reihe, Schnellzugriff als App-Symbole (vier pro Reihe bei 360px), Dialoge fahren unten an. Knöpfe in den Kacheln sind 44px groß |

## Barrierefreiheit

- Sichtbarer Rahmen in der Akzentfarbe bei Tastaturbedienung und ein Sprunglink zum Inhalt.
- Symbolknöpfe haben ein `aria-label`, Umschalter ein `aria-pressed`.
- Bei „Bewegung reduzieren“ entfallen Animationen und Übergänge.

## Sprache

Deutsch, Du-Form, kurze Sätze. Fehlermeldungen sagen, was zu tun ist, zum Beispiel „Bitte eine Adresse eingeben.“

## Regeln für Änderungen

- Vorhandene Variablen verwenden, bevor eine neue Farbe dazukommt.
- Die Akzentfarbe (`--mint`) sparsam einsetzen, höchstens ein gefüllter Hauptknopf pro Bereich (aktuell „Hinzufügen“ neben der Suche).
- Gerätenamen und importierte Texte nur mit `textContent` einsetzen, nie mit `innerHTML`.
- Neue Ansichten bei Tag und Nacht und bei 360, 700, 960 und 1190px prüfen.
