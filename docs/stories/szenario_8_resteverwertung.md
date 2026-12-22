# Szenario 8 – Die Resteverwertung (Planung)

> Teil von [docs/stories/user-stories.md](../docs/stories/user-stories.md).

## Inhalt

- Szenario-Narrativ (Rezept-Liste, Suche, Plan-Anpassung)
- US-801 (Rezept-Liste) [OBSOLET]
- US-802 (Rezept-Suche & Filter) [MVP]
- US-803 (Manuelle Plan-Anpassung) [SKELETON]
- US-804 (Kategorisierte Übersicht) [V2]

---

### Szenario 8: Die Resteverwertung (Planung)
> "Es ist Donnerstagabend, ich mache den Wochenplan. Ich schaue in den Kühlschrank und sehe noch einen halben Kürbis, der weg muss. Ich öffne die Rezeptsuche im Planungs-Modus und tippe 'Kürbis' ein. Die App zeigt mir alle Rezepte mit Kürbis. Ich filtere noch schnell nach 'Vegetarisch', weil ich für Dienstag noch ein fleischloses Gericht brauche. Ah, 'Kürbis-Risotto', das hatten wir lange nicht mehr. Ich ziehe es direkt auf den Dienstag im Plan."

**Abgeleitete User Stories:**

*   **US-801 (Rezept-Liste) [OBSOLET]:** Aufgelöst in US-602 und US-614. Ursprünglich: Als *Feierabend-Planer* möchte ich eine Liste aller meiner Rezepte sehen, um den Überblick zu behalten – Akzeptanzkriterien „Liste aller Rezepte" und „Klick auf ein Rezept öffnet die Detailansicht (bereichsweise bearbeitbar)".
    *   **Verbleib:** Rezept-Liste (alphabetisch) und Öffnen der Detailansicht sind Akzeptanzkriterium von US-602 (SKELETON), spezifiziert in `features/recipes.feature`. Bearbeiten in der Detailansicht ist US-614 (MVP).

*   **US-802 (Rezept-Suche & Filter) [MVP]:** Als *Feierabend-Planer* möchte ich die Rezept-Liste nach Titel, Zutaten oder Tags filtern, um bestimmte Gerichte zu finden.
    *   **Akzeptanzkriterien (MVP – Titelsuche und Tag-Filter):**
        *   Suchfeld (Titel). Die Suche findet Wortteile an beliebiger Stelle des Titels, z.B. findet „Spinat" auch „Nudeln mit Spinat-Mandel-Joghurt" – alphabetisch sortiert findet man ein Rezept sonst nur über sein erstes Wort.
        *   Filter nach Art des Gerichts: Rezept-Tags (US-609), Mehrfachauswahl möglich.
        *   Filter nach Inhalt: „enthält" oder „ohne" je Zutaten-Tag (US-904) – ein Rezept enthält einen Tag, wenn eine seiner Zutaten ihn trägt. „Vegetarisch" ist „ohne Fleisch, ohne Fisch".
    *   **Akzeptanzkriterien (V1 – Zutaten-Filter):**
        *   Zutaten-Filter.

*   **US-803 (Manuelle Plan-Anpassung) [SKELETON]:** Als *Feierabend-Planer* möchte ich Rezepte vormerken, um daraus meine Einkaufsliste zu erstellen.
    *   **Akzeptanzkriterien (SKELETON-Version - vereinfacht):**
        *   Umschalter „Vormerken“/„Vorgemerkt“ in jeder Zeile der Rezept-Liste und in der Rezept-Detailansicht
        *   Das Rezept wird zur *Vormerkung* (keine Tages-Zuordnung in SKELETON)
        *   Die Seite „Vorgemerkt“ zeigt eine flache Liste der vorgemerkten Rezepte mit "Entfernen"-Button
    *   **Akzeptanzkriterien (MVP-Version - mit Tagen):**
        *   Tage in derselben Ansicht: Kalender-/Wochendarstellung der *Vormerkungen*
        *   Drag & Drop von Vormerkungen auf Tage
        *   **Mengen-Anpassung:** Beim Zuordnen kann direkt die *Planungs-Portion* angepasst werden (Default: *Basis-Portion* des Rezepts)

*   **US-804 (Kategorisierte Übersicht) [V2]:** Als *Feierabend-Planer* möchte ich meine Rezepte in einer gruppierten Ansicht sehen (z.B. Hauptgerichte, Salate, Snacks), die meiner Nutzungshäufigkeit entspricht, um ohne Suche schnell Inspiration zu finden.
    *   **Akzeptanzkriterien:**
        *   Anzeige der Rezepte in definierten Sektionen (Reihenfolge konfigurierbar oder fest definiert: Hauptgericht Veggie/Fleisch, Salat, Suppe, etc.).
        *   Sektionen basieren auf Tag-Kombinationen.
        *   Diese Ansicht ersetzt die alphabetische Liste als Standardansicht der Rezept-Liste (die Startseite der Anwendung regelt US-001).
