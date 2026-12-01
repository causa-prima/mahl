# Lessons Learned

<!--
Inhalt: nur Defekte – falsche Ergebnisse (falsche Aussage, fehlerhafter Code oder Test,
widersprüchlicher Text). Umwege, Reibung und Abweichungen ohne Schaden → docs/kaizen/observations.md.
Definitionen (Schnitt, Reichweite, Ursache, Reaktion, Wahl der Maßnahme): docs/kaizen/process.md.
Technische Schuld gehört in docs/tech-debt.md, nicht hierher.
Einträge pro Session gruppiert, ein Bullet je Ursache (mehrere falsche Ergebnisse aus einer
Ursache = ein Eintrag; Stufe nach der Folge mit der größten Reichweite, seit nach der frühesten).
Die Session-Überschrift entsteht mit dem ersten Eintrag der Session; eine Session ohne Defekt hat
keine (Sessions zählt der Retro-Auslöser aus der Git-Historie).

Eintrag-Format (Übergang, bis der Prozess-Code eigene Felder kennt – process.md, „Übergang"):
  ## Session NNN – YYYY-MM-DD

  - **[IMPACT] [KATEGORIE] [KONTEXT] LL-S<NNN>-<n> – Kurztitel**
    Quelle: User | Subagent | Orchestrator   (Melder des Eintrags)
    Was: <falsches Ergebnis und Folgen>. Einstufung: DEFEKT, <GEFANGEN | DURCHGERUTSCHT seit S<NNN> (<committet | in Betrieb | an den User>)>, Gefunden durch: <USER | REVIEW | AUTOMATIK | SELBST | ANDERER AGENT>[, durchgelassen von: <…>]
    Warum: Ursache: <WERKZEUG | LÜCKE | REGEL FALSCH | NICHT IM KONTEXT | IM KONTEXT, NICHT ANGEWENDET | SONSTIGES> (geprüft: <Beleg am Log>). <ein Satz>
    Regel: Behandelt: <Fix-Commit / Maßnahme | Rückfall an CM-… | keine Pflicht (gefangen, erstmals) | begründet keine: <Grund>>
    CM-Bezug: <CM-ID>     (optional)

  IMPACT ist bei jedem Defekt MITTEL, gleich welche Stufe (Begründung: process.md, „Übergang").

  Zum Feld CM-Bezug: die Maßnahme, an der der Rückfall vermerkt oder die neue Maßnahme angelegt
  ist (die ID muss in countermeasures.md existieren); gibt es keine, entfällt die Zeile.
  `lessons.py add --cm-bezug` prüft es.
  (Zeilenanfang bewusst nicht „CM-Bezug:" – sonst zählte ein grep nach dem Feld diese Erklärung mit.)

  ID (neue Einträge): LL-S<NNN>-<n>, HINTER den Tags – vor [ würde es die Script-Regexes brechen.

Impact:     MITTEL (bis zur Umstellung des Codes)
Kategorien: PROZESS | AGENT | QUALITÄT | TOOLING
Kontext:    TDD | C#-Code | TS-Code | Bash/Permission | Mutation-Testing |
            Hook/Script | Review | Agent-Prompt | Skill-Nutzung | Gherkin |
            Doku | Kommunikation | Testing | Sonstiges

Alle Tags sind Pflicht. Schreiben per `python3 -m prozesscode.lessons add` (Skill closing-session).
-->

> **Dieser Header ist die kanonische Format-Quelle** (Eintrag-Format, IDs).
> **Definitionen** und Reaktionsregeln: `docs/kaizen/process.md`
> **Archiv:** `docs/kaizen/archive/`

---
