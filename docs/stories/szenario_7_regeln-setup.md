# Szenario 7 – Die Familienkonferenz (Regeln & Setup)

> Teil von [docs/stories/user-stories.md](../docs/stories/user-stories.md).

## Inhalt

- Szenario-Narrativ (Harte/Weiche Regeln, Fallback)
- US-701 (Harte Regeln / Ausschluss) [V1]
- US-702 (Sortier-Regeln / Präferenzen) [V1]
- US-703 (Fallback-Strategien) [V2]

---

### Szenario 7: Die Familienkonferenz (Regeln & Setup)
> "Wir sitzen zusammen und besprechen, wie wir uns ernähren wollen. Wir definieren harte Grenzen: Maximal 2x Fleisch pro Woche. Das sind Ausschlusskriterien für den Plan. Dann definieren wir unsere Wünsche: Wir wollen Rezepte bevorzugen, die wir lange nicht gegessen haben und die allen gut schmecken. Das sind Sortier-Regeln. Falls eine harte Regel wie 'Max 30 min Zeit' dazu führt, dass gar kein Rezept gefunden wird, soll das System nicht aufgeben, sondern stattdessen einfach 'kurze Rezepte bevorzugen' (Sortierung) nutzen, damit wir wenigstens einen Vorschlag bekommen."

**Abgeleitete User Stories:**

*   **US-701 (Harte Regeln / Ausschluss) [V1]:** Als *Feierabend-Planer* möchte ich "Harte Regeln" definieren (z.B. "Max 2x Fleisch", "Kein Schwein"), die Rezepte bei der Plan-Generierung strikt ausschließen, wenn das Limit erreicht ist.
    *   **Akzeptanzkriterien:**
        *   Definition von Limits (Count, Frequency) für Zutaten-Tags (ein Rezept zählt, wenn eine seiner Zutaten den Tag trägt) und für Rezept-Tags.
        *   Rezepte, die das Limit verletzen, werden nicht vorgeschlagen.
    *   **Akzeptanzkriterien (V2 – Zeitkomponenten):**
        *   Regeln können auf die Gesamtdauer oder eine einzelne Zeitkomponente (z.B. aktive Arbeitszeit, US-611) filtern.

*   **US-702 (Sortier-Regeln / Präferenzen) [V1]:** Als *Feierabend-Planer* möchte ich "Weiche Regeln" definieren (z.B. "Lange nicht gekocht", "Bevorzuge kurze Rezepte"), die die Reihenfolge der Vorschläge beeinflussen, ohne Kandidaten komplett zu entfernen.
    *   **Akzeptanzkriterien:**
        *   Gewichtung von Faktoren: Historie („lange nicht gekocht", aus der *Koch-Historie*, US-506) und Dauer. Bewertung als Faktor kommt mit US-513 (geparkt).
        *   Ergebnisliste wird basierend auf Score sortiert.

*   **US-703 (Fallback-Strategien) [V2]:** Als *Feierabend-Planer* möchte ich für harte Regeln einen Fallback definieren (z.B. "Wenn < 30min nichts findet, dann sortiere nach Dauer aufsteigend"), damit der Generator auch bei strengen Filtern Ergebnisse liefert.
    *   **Akzeptanzkriterien:**
        *   Verknüpfung einer *Harten Regel* mit einer *Sortier-Regel* als *Fallback-Strategie*.
        *   Hinweis an den Nutzer, wenn Fallback angewendet wurde.
    *   **Abgrenzung:** Die Rückfrage bei leerem Ergebnis (Regel für diesen Lauf abschalten) ist US-104; gemeinsamer Workshop mit US-104.
