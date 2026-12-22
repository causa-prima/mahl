# Szenario 0 – Der App-Start (Kontext)

> Teil von [docs/stories/user-stories.md](../docs/stories/user-stories.md).

## Inhalt

- Szenario-Narrativ (App-Start auf Handy/Tablet)
- US-001 (Geräte-Kontext) [MVP]

---

### Szenario 0: Der App-Start (Kontext)
> "Ich nehme mein Handy in die Hand, um einzukaufen. Die App öffnet direkt die Einkaufsliste. Später am Abend nehme ich das Tablet in der Küche. Die App öffnet direkt den Kochmodus für das heutige Rezept."

**Abgeleitete User Stories:**

*   **US-001 (Geräte-Kontext) [MVP]:** Als *Nutzer* möchte ich beim Öffnen der App sofort im richtigen Kontext sein, meist beim Rezept, das ich heute koche.
    *   **Akzeptanzkriterien (MVP – fester Standard):**
        *   Ohne Adresse öffnet die Anwendung das für heute vorgemerkte Rezept; gibt es keines, die Vorgemerkt-Seite.
        *   Löst die Übergangsregel in `features/navigation.feature` ab (bis dahin die Rezept-Liste).
    *   **Im Workshop zu klären:** was bei mehreren für heute vorgemerkten Rezepten geöffnet wird; „für heute" setzt Vormerkungen mit Tag voraus (MVP-Stufe von US-803).
    *   **Akzeptanzkriterien (PARKING – je Gerät einstellbar):**
        *   Einstellung "Standard-Startseite" in den Nutzereinstellungen pro Gerät speicherbar (z.B. Handy → Einkaufsliste, Tablet → Kochen).
        *   Beim App-Start wird die konfigurierte Ansicht geladen.
    *   **Herkunft der MVP-Stufe:** Hinweis des Users (2026-11-17): „In den meisten Fällen will ich direkt anfangen zu kochen, sodass das Rezept für den heutigen Tag der ideale Einstieg wäre. Wenn es keines gibt, dann der Pool / Wochenplan." US-501 („Vorgemerkt als Startseite") ging darin auf.
