# Szenario 9 – Datenpflege & Konfiguration

> Teil von [docs/stories/user-stories.md](../docs/stories/user-stories.md).

## Inhalt

- Szenario-Narrativ (Tag-Hierarchie, Einheiten, Vorrat, Tag-Sortierung, Backup)
- US-901 (Tag-Hierarchie) [V2]
- US-902 (Einheiten-Management) [MVP]
- US-903 (Profil-Verwaltung) [PARKING]
- US-904 (Zutaten-Verwaltung) [SKELETON]
- US-905 (Zutaten-Aliase) [V1]
- US-906 (Vorrats-Management) [MVP]
- US-907 (Tag-Sortierung) [OBSOLET]
- US-908 (Zutaten zusammenführen) [V2]
- US-909 (Backup erstellen) [V2]
- US-910 (Backup wiederherstellen) [V2]

---

### Szenario 9: Datenpflege & Konfiguration
> "Ich habe etwas Zeit und möchte meine Datenbank aufräumen. Ich sehe, dass ich viele Tags habe, die eigentlich zusammengehören. Ich ordne 'Rind', 'Schwein' und 'Geflügel' dem Ober-Tag 'Fleisch' zu. Jetzt greift meine Regel 'Kein Fleisch' automatisch auch für alle Hähnchen-Rezepte. Außerdem sehe ich, dass ich bei 'Mehl' noch keine Umrechnung habe. Ich trage ein: '1 EL = 12g', damit ich auch Rezepte nutzen kann, die diese Einheit nutzen. Schließlich markiere ich noch Salz und Öl als 'Immer vorrätig', damit diese Standard-Zutaten nicht ständig meine Einkaufsliste verstopfen.
>
> Danach kümmere ich mich um die Einkaufsliste: Ich möchte, dass sie so sortiert ist, wie ich durch meinen Stamm-Supermarkt laufe. Ich öffne die Einstellungen und schiebe die Tag-Gruppen in die richtige Reihenfolge: Erst 'Obst & Gemüse', dann 'Kühlregal', dann 'Trockensortiment'. Die App zeigt mir an, dass ich 'Getränke' vergessen habe, also füge ich das noch am Ende hinzu."

**Abgeleitete User Stories:**

*   **US-901 (Tag-Hierarchie) [V2]:** Als *Rezept-Sammler* möchte ich Zutaten-Tags strukturieren (z.B. "Rind", "Schwein" und "Geflügel" gehören zu "Fleisch"), damit Regeln wie "Kein Fleisch" auch Unterkategorien erfassen (DAG-Struktur).
    *   **Akzeptanzkriterien:**
        *   Die Liste der Zutaten-Tags erlaubt die Zuweisung von Eltern-Tags.
        *   Zyklen werden verhindert (Gerichteter azyklischer Graph).
    *   **Bis dahin:** Eine Zutat trägt die Tags beider Ebenen (Rinderhack: „Fleisch" und „Rind").

*   **US-902 (Einheiten-Management) [MVP]:** Als *Rezept-Sammler* möchte ich Umrechnungsfaktoren für Zutaten definieren (z.B. EL -> Gramm), damit die Einkaufsliste korrekte Summen bilden kann.
    *   **Akzeptanzkriterien:**
        *   Eingabe von Faktor X Einheit A = Y Einheit B.
    *   **Wirkung:** in den Summen der Einkaufsliste (US-201, Basiseinheit nach US-904) und bei den Einheiten der Zutatenzeile (US-607).

*   **US-903 (Profil-Verwaltung) [PARKING]:** Als *Feierabend-Planer* möchte ich Esser-Profile (z.B. "Kind 1") anlegen, damit ich für diese Personen spezifische Bewertungen und Vorlieben hinterlegen kann.
    *   **Akzeptanzkriterien:**
        *   CRUD für *Esser-Profile*.

*   **US-904 (Zutaten-Verwaltung) [SKELETON]:** Als *Rezept-Sammler* möchte ich neue Zutaten manuell anlegen und bearbeiten (Tags, Basiseinheit), damit ich sie in Rezepten nutzen kann.
    *   **Akzeptanzkriterien (SKELETON-Version):**
        *   Anlegen, Auflisten und Löschen von Zutaten (Name, Einheit); Löschsperre für verwendete Zutaten: US-602 (MVP). Bearbeiten ist auf MVP verschoben (`docs/reference/skeleton-spec.md`), Zutaten-Tags ebenfalls.
    *   **Akzeptanzkriterien (MVP-Version – Bearbeiten, Modifier, Zutaten-Tags):**
        *   Zutaten tragen *Zutaten-Tags*: was für eine Ware sie sind (z.B. „Gemüse", „Fleisch", „Schwein", „Milchprodukt"). Sie bilden eine eigene Liste, getrennt von den Rezept-Tags (US-609).
        *   Ein neuer Zutaten-Tag lässt sich beim Bearbeiten einer Zutat direkt anlegen (Eingabe mit Vorschlägen aus den vorhandenen Zutaten-Tags); Zutaten-Tags lassen sich umbenennen und löschen.
        *   Wirkung im MVP: Filter „enthält / ohne" der Rezept-Liste (US-802); später Regeln (US-701) und Laufweg (US-302).
        *   Eine Zutat kann bearbeitet werden (`PUT /api/ingredients/{id}` samt Edit-UI).
        *   Pro Zutat können Modifier angelegt und verwaltet werden (z.B. "stückig", "TK", "Dose").
        *   Modifier sind optional – eine Zutat ohne Modifier bleibt gültig.
        *   Gleiche Zutat mit unterschiedlichen **Produkt**-Modifiern erzeugt getrennte Einträge auf der Einkaufsliste (konsistent mit US-301). Ein **Zubereitungshinweis** (weich, geschmolzen, gehackt, lauwarm) trennt nicht: „Butter, weich" und „Butter" ergeben einen Eintrag.
        *   Im Workshop zu klären: wie Produkt-Modifier und Zubereitungshinweis auseinandergehalten werden. Vorschlag: eine kleine allgemeine Liste von Zubereitungshinweisen, Produkt-Modifier je Zutat; ein unbekannter Zusatz gilt zunächst als Produkt-Modifier – eine überflüssige Trennung auf der Einkaufsliste fällt auf und ist harmlos, eine falsche Zusammenlegung („Tomaten, stückig" + „Tomaten") führt zum falschen Einkauf. Grenzfälle hängen von der Zutat ab („gerieben" bei Käse).

*   **US-905 (Zutaten-Aliase) [V1]:** Als *Rezept-Sammler* möchte ich Aliase für Zutaten definieren (z.B. "Möhre" -> "Karotte"), um den Import und die Suche robuster zu machen.
    *   **Akzeptanzkriterien:**
        *   Verwaltung von *Zutaten-Aliasen* in der Zutaten-Maske.
    *   **Wirkung und weitere Quellen:** Aliase entstehen auch über US-604 (Import-Mapping) und US-908 (Zusammenführen). Sie wirken in der Zutatensuche (US-301), beim Zerlegen der Zutatenzeile (US-607) und beim Import (US-604, US-622).

*   **US-906 (Vorrats-Management) [MVP]:** Als *Feierabend-Planer* möchte ich Standard-Zutaten (Salz, Öl) in den Stammdaten als "Immer vorrätig" markieren, damit sie standardmäßig nicht auf der Einkaufsliste erscheinen (außer man erzwingt es).
    *   **Akzeptanzkriterien:**
        *   Checkbox "Immer vorrätig" in den Zutaten-Stammdaten.
        *   Diese Zutaten kommen nicht aus den Vormerkungen auf die Einkaufsliste (US-201).
        *   Von Hand lassen sie sich trotzdem auf die Liste setzen (US-301).

*   **US-907 (Tag-Sortierung) [OBSOLET]:** Aufgelöst in US-302. Ursprünglich: Als *Feierabend-Planer* möchte ich die globale Reihenfolge der Tags für die Einkaufsliste definieren, um Laufwege zu optimieren – Akzeptanzkriterien „Liste aller bekannten Tags", „Reihenfolge änderbar", „Hinweis, ob alle Zutaten abgedeckt sind".
    *   **Verbleib:** Auswahl und Reihenfolge der Laufweg-Gruppen samt Abdeckungs-Hinweis sind Akzeptanzkriterien von US-302 (V1).

*   **US-908 (Zutaten zusammenführen) [V2]:** Als *Rezept-Sammler* möchte ich zwei Zutaten zusammenführen (eine bleibt, die andere wird Alias), um Duplikate in der Datenbank zu bereinigen.
    *   **Akzeptanzkriterien:**
        *   Auswahl von Quell-Zutat (wird gelöscht) und Ziel-Zutat (bleibt).
        *   Name der Quell-Zutat wird als *Zutaten-Alias* der Ziel-Zutat hinzugefügt.
        *   Alle Referenzen in Rezepten werden automatisch auf die Ziel-Zutat umgebogen – so lässt sich auch eine verwendete Zutat entfernen, an der Löschsperre (US-602) vorbei.

*   **US-909 (Backup erstellen) [V2]:** Als *Rezepte-Sammler* möchte ich ein vollständiges Backup aller Anwendungsdaten erstellen (Rezepte, Zutaten, Bilder, Einstellungen), damit ich bei Datenverlust oder Umzug auf einen neuen Server wiederherstellen kann.
    *   **Akzeptanzkriterien:**
        *   Menü-Punkt "Backup erstellen" in den Einstellungen
        *   System erstellt ein Backup aller Anwendungsdaten (Datenbank + hochgeladene Dateien)
        *   Download als ZIP-Datei
        *   Backup enthält Timestamp im Dateinamen (z.B. `mahl-backup-2026-02-17-143000.zip`)

*   **US-910 (Backup wiederherstellen) [V2]:** Als *Rezepte-Sammler* möchte ich ein Backup wiederherstellen, um nach Datenverlust oder Migration auf einen neuen Server meine Daten zurückzuholen.
    *   **Akzeptanzkriterien:**
        *   Menü-Punkt "Backup wiederherstellen" in den Einstellungen
        *   Upload einer Backup-ZIP-Datei
        *   System prüft Backup-Integrität (enthält alle erforderlichen Komponenten?)
        *   Bestätigungsdialog: "Achtung: Alle aktuellen Daten werden überschrieben!"
        *   Nach Restore: Automatischer Neustart der App (oder Hinweis, dass User neu laden muss)
