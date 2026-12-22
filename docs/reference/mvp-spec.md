# MVP-Spezifikation

> **Status:** Nicht gestartet
>
> **Voraussetzung:** SKELETON vollständig abgeschlossen
>
> **Wann lesen:** Beim Start der MVP-Phase.
>
> **Wichtig:** Alle DB-Schema-Details, API-Routen und Verhaltenserwartungen in dieser Datei sind **vorläufige Planungsgrundlagen**, keine fixierten Specs. Für jede User Story entstehen die verbindlichen Verhaltenserwartungen erst im `gherkin-workshop`. Impl.-Details emergieren aus Tests.

---

## Ziel

Alle Features, die nötig sind, um dem Nutzer echten Mehrwert zu bieten. Nach MVP ist die App im Alltag nutzbar.

---

## User Stories (MVP)

Details zu jeder Story: `docs/stories/user-stories.md`

| Story | Beschreibung | Bereich |
|-------|-------------|---------|
| US-201 | Einkaufsliste folgt den Vormerkungen (MVP-Stufe) | Einkauf |
| US-202 | Menge eines Eintrags ändern | Einkauf |
| US-301 | Intelligente Artikelerfassung (Live-Suche) | Einkauf |
| US-306 | Offline-Verfügbarkeit der Einkaufsliste | Einkauf |
| US-307 | Non-Food-Items (Freitext-Einträge) | Einkauf |
| US-001 | Startseite: Rezept für heute, sonst Vorgemerkt-Seite (MVP-Stufe) | App-Start |
| US-510 | Quelle erfassen (Freitext, URLs, Bilder) und öffnen | Rezepte |
| US-607 | Zutaten-Zuordnung zu Schritten | Rezepte |
| US-609 | Manuelles Tagging samt Tag-Verwaltung | Rezepte |
| US-802 | Titelsuche und Tag-Filter der Rezept-Liste (MVP-Stufe) | Rezepte |
| US-610 | Gesamtzeit erfassen | Rezepte |
| US-614 | Rezept bearbeiten (auch Schritte) | Rezepte |
| US-902 | Einheiten-Management (Umrechnungsfaktoren) | Datenpflege |
| US-904 | Zutat bearbeiten, Modifier, Zutaten-Tags (MVP-Stufe) | Datenpflege |
| US-906 | Vorrats-Management ("Immer vorrätig"-UI) | Datenpflege |

