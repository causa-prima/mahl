# Lessons Learned

<!--
Format: Einträge pro Session gruppiert. Ein Bullet pro Erkenntnis.
Pflicht: Jede Session endet mit mindestens einem Eintrag – "Keine Learnings" nur mit expliziter Begründung.
Technische Schuld gehört in docs/tech-debt.md, nicht hierher.

Eintrag-Format:
  ## Session NNN – YYYY-MM-DD

  - **[IMPACT] [KATEGORIE] [KONTEXT] LL-S<NNN>-<n> – Kurztitel**
    Quelle: User | Subagent | Orchestrator   (Herkunft des Eintrags)
    Was: Ein Satz – was ist passiert?
    Warum: Ein Satz – Ursache.
    Regel: Die destillierte Erkenntnis (imperative Form).
    CM-Bezug: <CM-ID> | neu     (Pflicht bei KRITISCH/HOCH, sonst optional)

  Beispiel:
  - **[HOCH] [PROZESS] [TDD] LL-S084-1 – Content-Hash ohne stabile Sortierung nicht killbar**
    Was: ETag-Mutant überlebte, weil die Collection-Reihenfolge nicht deterministisch war.
    Warum: OrderBy(name) fehlte → Insertion-Order ≠ alphabetisch.
    Regel: Content-Hash über Collections immer auf eine stabile Sortierung stützen.
    CM-Bezug: neu

  Zum Feld CM-Bezug: Die ID der Maßnahme, an die das Finding anschließt, oder `neu`, wenn
  dafür erst eine entstehen muss (die ID muss in countermeasures.md existieren). Pflicht bei
  KRITISCH und HOCH; bei MITTEL/GERING optional – besteht ein Bezug, gehört er hinein, sonst
  entfällt die Zeile. `lessons.py add --cm-bezug` erzwingt und prüft es.
  (Zeilenanfang bewusst nicht „CM-Bezug:" – sonst zählt der Auswertungs-grep des kaizen-Skills
  diese Erklärung als Eintrag mit.)

  ID (neue Einträge): LL-S<NNN>-<n>, HINTER den Tags – vor [ würde es die Script-Regexes brechen.
  Vorausschauende Beobachtungen → docs/kaizen/observations.md.

Impact:     KRITISCH | HOCH | MITTEL | GERING
Kategorien: PROZESS | AGENT | QUALITÄT | TOOLING
Kontext:    TDD | C#-Code | TS-Code | Bash/Permission | Mutation-Testing |
            Hook/Script | Review | Agent-Prompt | Skill-Nutzung | Gherkin |
            Doku | Kommunikation | Testing | Sonstiges

Alle Tags sind Pflicht. Definitionen und Reaktionsregeln: docs/kaizen/process.md

Vor dem Eintrag prüfen (überall Ja): (1) Gab es ein falsches Agenten-Verhalten das wieder auftreten kann – auch mit Config-Fix? (2) Kann die Situation grundsätzlich wiederkehren bzw. liegt eine wiederkehrende Tätigkeits-Klasse darunter? (3) Ist die Regel ein Agenten-Verhalten/-Urteil – keine statische, nachschlagbare Tatsache? Nein → kein Eintrag (Infra-/Tool-Fakt → docs/process/dev-workflow.md / Code-Kommentar; einmalige Situation → gar nicht). Bei (2) auf Klassen-Ebene formulieren. Details: docs/kaizen/process.md

Nach der Sitzung prüfen: Gehört ein Eintrag in principles.md oder countermeasures.md?
KRITISCH-Findings werden sofort behandelt (Andon-Cord) – hier trotzdem dokumentieren.
-->

> **Dieser Header ist die kanonische Format-Quelle** (Eintrag-Format, IDs, Erfassungs-Test).
> **Definitionen** (Impact/Kategorie/Kontext) + Reaktionsregeln: `docs/kaizen/process.md`
> **Archiv:** `docs/kaizen/archive/`

---

## Session 156 – 2026-11-28

- **[MITTEL] [AGENT] [Doku] LL-S156-1 – Rückfall- und Behandlungsvermerke gemeldet, die es nicht gab**
  Quelle: Orchestrator
  Was: Die Handliste der ersten Retro (S155) nannte vier offene Rückfälle; die CM-Bezug-Felder der Periode nannten sechs weitere, die an keiner Maßnahme standen. LL-S155-1 behauptete 'Behandelt: Rückfall an CM-S095-2', der Vermerk fehlte. LL-S143-2 galt als offen, war aber an CM-S070-1 vermerkt (geprüft in S156: grep je LL-ID in countermeasures.md).
  Warum: Die Liste entstand aus der Teilsichtung beim Erfassen, nicht aus einem Abgleich jeder ID gegen countermeasures.md; der Vermerk in LL-S155-1 war beabsichtigt und wurde nie ausgeführt. Neues Modell: Defekt, durchgerutscht seit S155 (committet), gefunden in der Retro S156; Ursache im Kontext, nicht angewendet (Prinzip Vollständige Zerlegung, Dimension Quellen).
  Regel: Einen Vermerk-Stand nie aus der Erinnerung melden, sondern jede ID gegen die Zieldatei abgleichen; einen angekündigten Vermerk im selben Zug schreiben. Behandelt: Vermerke in der Retro S156 nachgetragen; für den Skill festgehalten, dass der Schritt Wirksamkeit mechanisch mit dem ID-Abgleich beginnt (Erfahrungen der ersten Retro).
  CM-Bezug: CM-S095-2

- **[HOCH] [AGENT] [Mutation-Testing] LL-S156-2 – Übertrag einer KRITISCH-Behebung mit einer Begründung verworfen, die eine vorhandene OBS widerlegte**
  Quelle: Orchestrator
  Was: In S155 wurde für LL-S151-2 (Speicher-Absturz der WSL-VM durch mutmut) der Übertrag der Parallelitäts- und Speichergrenze auf Stryker als 'begründet keine (60 Läufe seit 2026-11-18 ohne erfassten Absturz, ungeprüft am Log)' festgehalten und committet. OBS-S153-3 belegte zu dem Zeitpunkt schon zwei Stryker-Läufe, die wegen Speicherknappheit beendet wurden; keine der beiden Stryker-Konfigurationen setzte eine Parallelität (geprüft in S156).
  Warum: Gesucht wurde nach Abstürzen im Log, nicht nach allen Quellen zum selben Werkzeug (OBS, frühere LL). Neues Modell: Defekt, durchgerutscht seit S155, gefunden in der Retro S156 (Behandlungsprüfung); Ursache im Kontext, nicht angewendet (Prinzip Vollständige Zerlegung, Dimension Quellen).
  Regel: Ein 'begründet keine' gegen die Tracker zum selben Werkzeug halten (OBS, LL, TD), bevor es steht. Behandelt: Poka-yoke in S156 – beide Stryker-Wrapper in Speichergruppe mit fester Parallelität, Gegenprobe parallel gelaufen; Rückfall an CM-S140-3 vermerkt.
  CM-Bezug: CM-S140-3

- **[GERING] [AGENT] [Doku] LL-S156-3 – Aussage eines Skills über ein Werkzeug ungeprüft in einen anderen Skill übernommen**
  Quelle: Orchestrator
  Was: Im Skill committing begründete ich, dass ein Nachtrag an einer Maßnahme die Fall-ID behält, mit 'die Zählung braucht sie' – übernommen aus dem Skill kaizen ('Ohne ihn zählt retro_report.py den Rückfall nicht'). retro_report.load_cm liest von einer Maßnahme nur Kopf, Metadaten und Problem; vor dem Commit nachgeprüft und korrigiert.
  Warum: Die Vorschrift eines Skills wurde als Beschreibung des Werkzeugs genommen. Neues Modell: Defekt, gefangen, selbst gefunden; Ursache im Kontext, nicht angewendet (Prinzip 'Eine Vorschrift beschreibt nicht die Praxis').
  Regel: Eine Werkzeug-Aussage aus einem Skill vor dem Weitergeben am Code prüfen. Behandelt: korrigiert; keine Pflicht (gefangen, erstmals); die falsche Aussage im Skill kaizen ist für die Überführung festgehalten.
  CM-Bezug: CM-S064-1

- **[GERING] [QUALITÄT] [Testing] LL-S156-4 – Gegenproben gebaut, die nicht hätten anschlagen können**
  Quelle: Orchestrator
  Was: Drei Fälle in S156: Die erste Live-Probe der C#-Checks traf immutability nicht, weil der Check Zeilen mit new List<…> als lokale Instanziierung ausnimmt; ein Test las den Default-Parameter per inspect, unter mutmut aber sieht er die Original-Signatur; eine Assertion 2 * 8 < 22 konnte nie rot werden. Alle drei fielen beim Lesen der Ergebnisse auf und sind ersetzt (zweite Probe, Verhaltenstest mit Handgegenprobe, Assertion gestrichen).
  Warum: Der Aufbau folgte dem angenommenen Verhalten des Prüflings, nicht seinem gelesenen Code. Neues Modell: Defekt, gefangen, selbst gefunden; Ursache im Kontext, nicht angewendet (Prinzip Die Gegenprobe; es griff erst nach dem Lauf).
  Regel: Vor einer Gegenprobe den Code des Prüflings lesen, welche Eingabe er tatsächlich erfasst. Behandelt: keine Pflicht (gefangen, erstmals); der Fall reiht sich in die Klasse von CM-S116-1 ein.
  CM-Bezug: CM-S116-1
