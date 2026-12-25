# Todo

Stand: 25.12.2026. Vorhandene Funktionen stehen in [feature.md](feature.md).

## Als Nächstes

- [ ] **Doppelte Funde zusammenfassen:** Geräte mit HTTP und HTTPS erscheinen unter „Entdecken“ zweimal. Eine bereits gespeicherte HTTP-Adresse wird über HTTPS erneut vorgeschlagen.
- [ ] **NPM-Link prüfen:** Der gespeicherte Link auf Port 81 wird nicht mehr gefunden. Auf dem Host läuft jetzt das Node64-Gateway. Link anpassen oder entfernen.
- [ ] **Privaten Paperless-Link prüfen:** Port 8000 antwortet mit 404. Port 8070 auf demselben Host antwortet mit 400; klären, ob Paperless dort läuft.
- [ ] **Startsammlung angleichen:** Beide Links auch in `discovered.json` korrigieren, sonst kommen sie in neuen Browsern wieder.
- [ ] **Server-Neustart testen:** Prüfen, dass `homelab-home` nach einem Neustart ohne `host not found in upstream` hochfährt.

## Kleinere Verbesserungen

- [ ] **Verschwundene Geräte aufräumen:** Nicht mehr erreichbare Funde bleiben unbegrenzt in der Historie. Zum Beispiel nach 30 Tagen entfernen.
- [ ] **Mehrere Dienste pro Port:** „Hinzufügen“ erkennt Dienste nur an Host und Port. Zwei Dienste unter verschiedenen Pfaden gelten als derselbe.
- [ ] **Symbolfarbe genauer zuordnen:** `tone()` sucht „ai“ und „ki“ mitten im Wort. „Mail“ bekommt dadurch die KI-Farbe.
- [ ] **Mehr Dienste erkennen:** Grafana, Metabase, Vaultwarden, Prometheus, Coolify, Baserow, Reolink und TrueNAS landen bisher unter „Sonstiges“.

## Ideen, noch nicht entschieden

- [ ] **Sammlung auf dem Server speichern:** Damit Handy und PC dieselbe Liste zeigen. Vorher klären, wer ohne Login ändern darf.
- [ ] **Erinnerung an den Export:** Hinweis, wenn die Sammlung lange nicht gesichert wurde.
- [ ] **Helles Farbschema:** Bisher gibt es nur das dunkle.

## Erledigt

- [x] nginx startet auch ohne erreichbaren Suchdienst (25.12.2026)
- [x] Projektübersicht in [PROJEKT.md](PROJEKT.md) (25.12.2026)
