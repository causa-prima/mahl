# Szenario 1 – Die Planung am Donnerstagabend

> Teil von [docs/stories/user-stories.md](../docs/stories/user-stories.md).

## Inhalt

- Szenario-Narrativ (Planung am Abend, Wizard, Regeln)
- US-101 (Planungs-Wizard) [V1]
- US-102 (Muss-Zutaten) [V1]
- US-103 (Muss-Rezepte) [OBSOLET]
- US-104 (Session-Regeln) [V2]
- US-105 (Automatische Vorschläge & Regeln) [V1]
- US-106 (Besuchs-Planung) [OBSOLET]
- US-107 (Tagesregeln) [V1]
- US-108 (Zeit-Budget) [OBSOLET]
- US-109 (Konfliktlösung) [OBSOLET]
- US-110 (Vorschlag ändern) [V2]

---

### Szenario 1: Die Planung am Donnerstagabend
> "Es ist Donnerstag Abend. Nach einem langen Tag sind die Kinder endlich im Bett. Oh nein, morgen muss ja für die kommende Woche eingekauft werden! Ich starte den Planungs-Assistenten. Er fragt mich zuerst, bis wann ich planen möchte und schlägt er mir nächsten Donnerstag vor. Dann fragt er: 'Muss etwas weg?'. Ich schaue in den Kühlschrank: 'Ja, der halbe Kürbis!'. Ich gebe 'Kürbis' ein. Nächste Frage: 'Gibt es Wünsche?'. Ich denke an den Geburtstag am Samstag und füge eine Maitorte und Blätterteigschnecken als Snacks hinzu. Dabei erhöhe ich gleich die Menge der Blätterteigschnecken für den Besuch. Nächste Frage: 'Welche Regeln soll ich beachten'? Ich sehe die Regeln für nur einmal Fleisch in der Woche, kurze Rezepte am Dienstag (da ist Fußball) und das Pfannkuchen-Frühstück am ersten Sonntag im Monat - das passt! Er generiert einen Vorschlag, der den Kürbis verwertet und den Rest auffüllt. Perfekt!"

**Abgeleitete User Stories:**

*   **US-101 (Planungs-Wizard) [V1]:** Als *Feierabend-Planer* möchte ich durch einen Assistenten geführt werden (Enddatum -> Reste -> Wünsche -> Regeln -> Generierung), damit ich nichts vergesse und der Prozess strukturiert ist.
    *   **Akzeptanzkriterien:**
        *   Der Wizard zeigt einen Eingabedialog für das "Enddatum" (Default: 7 Tage nach dem aktuellen Datum).
        *   Bestehende *Vormerkungen* bleiben erhalten; nur leere Slots bis zum Enddatum werden aufgefüllt.
        *   **Wünsche:** Im Schritt „Wünsche" lassen sich Rezepte für bestimmte Tage festlegen (z.B. für einen Geburtstag); dabei kann direkt die *Planungs-Portion* angepasst werden (Default: *Basis-Portion* des Rezepts) – wie beim Zuordnen einer *Vormerkung* zu einem Tag (US-803). Wünsche gehören zum *Planungs-Entwurf*: Der Generator überschreibt sie nicht, beim Abbruch verschwinden sie mit.
        *   Validierung: Wenn bis zum Enddatum keine Slots frei sind, erscheint eine Meldung (Optionen: Enddatum anpassen oder Abbrechen).
        *   Abbruch des Wizards verwirft den *Planungs-Entwurf*.
        *   Abschluss ("Plan übernehmen") speichert die generierten Einträge als *Vormerkungen*.

*   **US-102 (Muss-Zutaten) [V1]:** Als *Feierabend-Planer* möchte ich Zutaten angeben, die verbraucht werden müssen (Reste), damit der Algorithmus passende Rezepte priorisiert.
    *   **Akzeptanzkriterien:**
        *   Eingabe von Zutaten über Suche/Autocomplete.
        *   Der Algorithmus priorisiert Rezepte, die diese Zutaten enthalten (höherer Score).
        *   Wenn keine Rezepte gefunden werden, wird der Nutzer informiert.

*   **US-103 (Muss-Rezepte) [OBSOLET]:** Aufgelöst in US-101 und US-803. Ursprünglich: Als *Feierabend-Planer* möchte ich Rezepte vorab festlegen (z.B. für Geburtstag), um die der restliche Plan herumgebaut wird – Akzeptanzkriterien „Rezepte für bestimmte Tage pinnen", „Planungs-Portion beim Auswählen anpassen", „vom Generator nicht überschrieben".
    *   **Verbleib:** Der Schritt „Wünsche" im Wizard ist Akzeptanzkriterium von US-101 (V1); Wünsche gehören zum *Planungs-Entwurf*. Tag und *Planungs-Portion* einer *Vormerkung* sind die MVP-Stufe von US-803.

*   **US-104 (Session-Regeln) [V2]:** Als *Feierabend-Planer* möchte ich im Wizard die Regeln für diese spezifische Planung anpassen (z.B. "Dienstag fällt Fußball aus, also gehen auch längere Rezepte"), ohne die globalen Einstellungen zu ändern.
    *   **Akzeptanzkriterien:**
        *   Wizard-Schritt zur Übersicht der aktiven Regeln (Global & Tagesregeln).
        *   Möglichkeit, Regeln für diesen Lauf zu deaktivieren oder temporäre Regeln hinzuzufügen.
        *   Findet der Generator wegen zu strenger Regeln nichts, erscheint eine Meldung, und der Wizard bietet an, eine *Harte Regel* für diesen Lauf abzuschalten.
    *   **Im Workshop zu klären (gemeinsam mit US-703):** ob neben der Rückfrage auch der automatische Fallback nötig ist – sonst US-703 parken.

*   **US-105 (Automatische Vorschläge & Regeln) [V1]:** Als *Feierabend-Planer* möchte ich, dass der Rest des Plans automatisch basierend auf Regeln (Abwechslung, Beliebtheit, Dienstag=Schnell, Sonntag=Pfannkuchen) aufgefüllt wird.
    *   **Akzeptanzkriterien:**
        *   Leere Slots werden automatisch gefüllt; ausgelöst im Planungs-Wizard (US-101), der auch den Zeitraum festlegt.
        *   Global definierte *Harte Regeln* (US-701, z.B. "Max 2x Fleisch") werden strikt eingehalten.
        *   *Sortier-Regeln* (US-702, z.B. lange nicht gekocht) beeinflussen die Auswahl; ohne sie wird unter regelkonformen Rezepten zufällig gewählt.
        *   *Tagesregeln* (z.B. "Dienstag < 30min") werden eingehalten (erfordert US-107).
    *   **Im Workshop zu klären:** wie „Abwechslung" gesichert wird – ohne Regel kann der Zufall dasselbe Rezept mehrfach in einen Plan setzen; „lange nicht gekocht" (US-702) braucht die Koch-Historie (US-506).
    *   **Stufe:** V1, weil das MVP von Hand plant (vormerken, auf Tage verteilen, US-803).

*   **US-106 (Besuchs-Planung) [OBSOLET]:** Absorbiert in US-101 (Schritt „Wünsche", vormals US-103) und US-803 (MVP) – Planungs-Portion pro *Vormerkung* ist dort bereits als Akzeptanzkriterium enthalten.

*   **US-107 (Tagesregeln) [V1]:** Als *Feierabend-Planer* möchte ich Regeln für spezifische Tage definieren können (z.B. "1. Sonntag im Monat = Pfannkuchen"), damit wiederkehrende Rituale automatisch eingeplant sind.
    *   **Akzeptanzkriterien:**
        *   Regeln können an Wochentage oder Datums-Muster (z.B. "jeden 1. Sonntag") gebunden werden.

*   **US-108 (Zeit-Budget) [OBSOLET]:** Aufgelöst in US-611, US-107 und US-701. Ursprünglich: Als *Feierabend-Planer* möchte ich sicherstellen, dass an stressigen Tagen (Dienstag = Fußball) nur schnelle Rezepte vorgeschlagen werden, damit das Kochen in den Tagesablauf passt.
    *   **Verbleib:** Die detaillierte Zeit-Erfassung (Vorbereitung, Kochen, Backen, Ruhen) ist US-611 (V2). „Dienstag nur schnelle Rezepte" ist eine Tagesregel (US-107, wirksam mit der V1-Stufe von US-105). Regeln auf eine einzelne Zeitkomponente (z.B. aktive Arbeitszeit) sind die V2-Stufe von US-701.

*   **US-109 (Konfliktlösung) [OBSOLET]:** Aufgelöst in US-104. Ursprünglich: Als *Feierabend-Planer* möchte ich informiert werden, wenn meine Regeln zu streng sind (keine Vorschläge gefunden), und gefragt werden, welche Regel ich temporär lockern möchte – Akzeptanzkriterien „Meldung bei leerer Ergebnismenge" und „Nutzer wählt, welche Harte Regel ignoriert wird".
    *   **Verbleib:** Die Rückfrage bei leerem Ergebnis ist Akzeptanzkriterium von US-104 (V2) – sie schaltet eine Regel für diesen Lauf ab. Den automatischen Weg beschreibt US-703.

*   **US-110 (Vorschlag ändern) [V2]:** Als *Feierabend-Planer* möchte ich einen Vorschlag im generierten Plan ändern, falls er mir nicht zusagt.
    *   **Akzeptanzkriterien:**
        *   Option A: "Slot leeren" (entfernt Eintrag, Slot ist frei für neue manuelle Zuordnung).
        *   Option B: "Alternative vorschlagen" (ersetzt Eintrag durch den nächstbesten Kandidaten aus dem Algorithmus).
