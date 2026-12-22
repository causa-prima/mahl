# Szenario 2 – Der Vorrats-Check (Freitagmorgen)

> Teil von [docs/stories/user-stories.md](../docs/stories/user-stories.md).

## Inhalt

- Szenario-Narrativ (Pantry-Check, Mengen-Anpassung, Fix-Einträge)
- US-201 (Pantry-Check) [SKELETON]
- US-202 (Mengen-Anpassung) [MVP]
- US-203 (Fix-Eintrag) [V1]
- US-204 (Ziel-Menge & Inventur) [PARKING]

---

### Szenario 2: Der Vorrats-Check (Freitagmorgen)
> "Der Plan steht. Bevor ich einkaufen gehe, öffne ich die Einkaufsliste. Die App zeigt mir alle benötigten Zutaten. Ich gehe zum Vorratsschrank. 'Mehl haben wir noch', klick, abgehakt. 'Milch... oh, nur noch ein Schluck da', ich lasse es auf der Liste, reduziere aber die Menge von 2 auf 1 Liter. 'Salz' wird gar nicht erst angezeigt, weil es als 'Immer da' markiert ist. Perfekt, jetzt habe ich nur das auf der Liste, was ich wirklich kaufen muss."

**Abgeleitete User Stories:**

*   **US-201 (Pantry-Check) [SKELETON]:** Als *Feierabend-Planer* möchte ich vor dem Einkauf eine Liste aller benötigten Zutaten sehen und vorhandene Dinge abhaken, damit ich nichts Doppeltes kaufe.
    *   **Akzeptanzkriterien:**
        *   Liste zeigt alle Zutaten aus dem Plan (Ausschluss von „Immer vorrätig": US-906).
        *   Abhaken markiert das Item als "abgehakt". Item wird nicht gelöscht, sondern in den Bereich "Abgehakt" verschoben (siehe US-303).
    *   **Akzeptanzkriterien (MVP – Liste folgt den Vormerkungen):**
        *   Die Einkaufsliste folgt den Vormerkungen: Vormerken bringt die Zutaten eines Rezepts auf die Liste, Entfernen nimmt sie wieder herunter. Der Button „Auf die Einkaufsliste" entfällt.
        *   Eigene Artikel (US-301, US-307) und von Hand geänderte Mengen (US-202) bleiben dabei erhalten: Eine Änderung der Rezeptmenge wird auf die gespeicherte Menge angewandt.
    *   **Im Workshop zu klären (gemeinsam mit US-301, US-307 und US-202):** ob das MVP direkt nachführt oder als Zwischenschritt ergänzend übernimmt – ergänzendes Übernehmen verdoppelt die Mengen, solange nicht festgehalten wird, welche Vormerkungen schon auf der Liste sind. Ohne festen Einkaufs-Zyklus: was mit einem abgehakten Eintrag geschieht, dessen Menge durch eine neue Vormerkung steigt, und wann Abgehaktes von der Liste verschwindet – aus diesem Grund verwarf ADR-S154-2 das Nachführen für den SKELETON.
    *   **Implementierungshinweis:** Teilt die Listenkomponente mit US-303. Beim Implementieren: Tests für den "zuhause vor dem Einkauf"-Kontext schreiben.
    *   **Stufen:** Im SKELETON übernimmt ein Button auf der Vorgemerkt-Seite die Zutaten und ersetzt die Liste; Abhaken spezifiziert US-303. Ab MVP folgt die Liste den Vormerkungen. Der Ausschluss von „Immer vorrätig" kommt mit US-906 (MVP). Spezifikation: `features/shopping-lists.feature`.

*   **US-202 (Mengen-Anpassung) [MVP]:** Als *Feierabend-Planer* möchte ich die Menge von Artikeln auf der Liste reduzieren (z.B. "brauche nur noch die Hälfte"), um Reste zu berücksichtigen.
    *   **Akzeptanzkriterien:**
        *   Menge jedes Eintrags ist editierbar (langer Druck öffnet die Detail-Ansicht, US-301).
        *   Gespeichert wird die Menge selbst, nicht ihre Abweichung von den Rezepten.
        *   Die Detail-Ansicht zeigt die Menge je vorgemerktem Rezept und ihre Summe, unabhängig von der gespeicherten Menge.
        *   Ändern sich danach die Vormerkungen, wird die Änderung der Rezeptmenge auf die gespeicherte Menge angewandt: 300 g laut Rezepten, korrigiert auf 100 g, ein weiteres Rezept mit 150 g vorgemerkt → 250 g.
    *   **Im Workshop zu klären (gemeinsam mit US-301, US-307 und der MVP-Stufe von US-201):** was eine Menge von 0 oder darunter bewirkt (Eintrag entfernen oder abhaken?); Randfall beim Entfernen: 300 g, korrigiert auf 100 g, das 200-g-Rezept entfernt → −100 g, Eintrag weg; dasselbe Rezept wieder vorgemerkt → 200 g statt der vorherigen 100 g; Offline-Konflikt (US-306): Menge offline von 300 g auf 100 g korrigiert, während online ein 150-g-Rezept vorgemerkt und auf 450 g nachgeführt wird – bei Last-Write-Wins (ADR-S000-13) geht eine der beiden Änderungen ganz verloren.

*   **US-203 (Fix-Eintrag) [V1]:** Als *Feierabend-Planer* möchte ich bestimmte Artikel (z.B. Milch, Joghurt) auf der Einkaufsliste "pinnen", damit sie nach dem Einkauf wieder auf der Liste stehen, auch wenn ich sie abgehakt habe.
    *   **Akzeptanzkriterien:**
        *   Artikel können als *Fix-Eintrag* markiert werden.
        *   Beim Abhaken wandern sie wie jeder Eintrag in den Bereich „Abgehakt" (US-303).
        *   Beim Öffnen der Einkaufsliste weist ein Hinweis auf abgehakte Fix-Einträge hin und bietet an, alle wieder auf die Liste zu übernehmen.
    *   **Im Workshop zu klären:** ob zusätzlich ein automatischer Weg zurück nötig ist. Erwogen: eine Frist nach dem letzten Abhaken – allein verworfen, weil ein beim Pantry-Check zuhause bewusst abgehakter Fix-Eintrag sonst vor dem Einkauf wieder offen wäre; Rückkehr, wenn Zutaten aus Vormerkungen dazukommen – trägt nicht, wenn ohne geplante Rezepte eingekauft wird. Einen festen Einkaufs-Zyklus gibt es nicht.
    *   **Anlass:** In Bring! stehen Dauer-Artikel bisher ohne Menge auf der Liste: Eine Menge setzt sich nicht zurück, und ein abgehakter Eintrag kommt nicht von selbst wieder. Die nötige Menge schätzt man beim Pantry-Check im Kopf. Ziel-Mengen: US-204.

*   **US-204 (Ziel-Menge & Inventur) [PARKING]:** Als *Feierabend-Planer* möchte ich für Fix-Einträge und immer vorrätige Zutaten eine Ziel-Menge hinterlegen, damit ich beim Pantry-Check nur nachsehe, wie viel da ist, und die fehlende Menge auf die Liste kommt.
    *   **Akzeptanzkriterien:**
        *   Ziel-Menge oder Ziel-Bereich je Fix-Eintrag (US-203) und je Zutat mit „Immer vorrätig" (US-906).
        *   Beim Pantry-Check ergibt sich die Menge auf der Liste aus Ziel-Menge minus Bestand.
        *   Für die immer vorrätigen Zutaten gibt es eine Inventur als eigenen Ablauf – sie stehen sonst nicht auf der Liste.
    *   **Anlass:** wie bei US-203 – die Menge eines Dauer-Artikels rechnet man heute beim Pantry-Check im Kopf aus.
