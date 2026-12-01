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

Eintrag-Format (Werte und Regeln: process.md – Reichweite, Tätigkeit und Fehlgriff, Ursache, Reaktion):
  ## Session NNN – YYYY-MM-DD

  - **LL-S<NNN>-<n> – Kurztitel**
    Quelle: User | Subagent | Orchestrator   (Melder des Eintrags)
    Stufe: GEFANGEN | DURCHGERUTSCHT seit S<NNN>|? (committet | in Betrieb | an den User)
    Gefunden durch: USER | REVIEW | AUTOMATIK | SELBST | ANDERER AGENT[; durchgelassen von: <…>]
    Tätigkeit: AUSSAGE | AUFTRAG | PRÜFURTEIL | PROZESSCODE | PRODUKTCODE | DOKU | BETRIEB
    Fehlgriff: SCHUTZ ENTFERNT | PRÜFUNG UNTAUGLICH | UNGEPRÜFT | UNVOLLSTÄNDIG | ANDERE GRÖSSE |
               REGEL VERFEHLT | AUSFÜHRUNG | SONSTIGES
    Ursache: <WERKZEUG | LÜCKE | REGEL FALSCH | NICHT IM KONTEXT | IM KONTEXT, NICHT ANGEWENDET | SONSTIGES>[ – <Anker>] (geprüft: <Beleg am Log>)
    Was: <falsches Ergebnis und Folgen>
    Warum: <wie es dazu kam>
    Behandelt: <Fix-Commit / Maßnahme | Rückfall an CM-… | begründet keine: <Grund>>
    CM-Bezug: <CM-ID>     (optional)

  Die Zeile Fehlgriff entfällt bei der Ursache WERKZEUG. Den Anker der Regel trägt die Ursache genau
  bei REGEL FALSCH, NICHT IM KONTEXT und IM KONTEXT, NICHT ANGEWENDET.

  Zum Feld CM-Bezug: die Maßnahme, an der der Rückfall vermerkt oder die neue Maßnahme angelegt
  ist; gibt es keine, entfällt die Zeile. Die Maßnahme muss existieren und den Eintrag schon
  nennen – erst vermerken, dann erfassen; die zu vermerkende ID nennt `lessons add`.
  (Zeilenanfang bewusst nicht „CM-Bezug:" – sonst zählte ein grep nach dem Feld diese Erklärung mit.)

Schreiben per `python3 -m prozesscode.lessons add` (Skill closing-session) – es prüft Werte,
Kombinationen, Anker und CM-Bezug.
-->

> **Dieser Header ist die kanonische Format-Quelle** (Eintrag-Format, IDs).
> **Definitionen** und Reaktionsregeln: `docs/kaizen/process.md`
> **Archiv:** `docs/kaizen/archive/`

---

## Session 156 – 2026-11-28

- **LL-S156-1 – Rückfall- und Behandlungsvermerke gemeldet, die es nicht gab**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S155 (committet)
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Handliste geschrieben in 4a7c88b2.jsonl:6897, nach dem letzten Compact 4a7c88b2.jsonl:4858; dazwischen kein Abgleich je LL-ID gegen countermeasures.md, nur Köpfe einzelner Maßnahmen; Prinzipien im Kontext; Fund ohne Anstoß des Users in c604b8e3.jsonl:190)
  Was: Die Handliste der ersten Retro (S155) nannte vier offene Rückfälle; die CM-Bezug-Felder der Periode nannten sechs weitere, die an keiner Maßnahme standen. LL-S155-1 behauptete 'Behandelt: Rückfall an CM-S095-2', der Vermerk fehlte. LL-S143-2 galt als offen, war aber an CM-S070-1 vermerkt (geprüft in S156: grep je LL-ID in countermeasures.md).
  Warum: Die Liste entstand aus der Teilsichtung beim Erfassen, nicht aus einem Abgleich jeder ID gegen countermeasures.md (Vollständige Zerlegung, Dimension Quellen); der Vermerk in LL-S155-1 war beabsichtigt und wurde nie ausgeführt.
  Behandelt: Vermerke in der Retro S156 nachgetragen; der Schritt Wirksamkeit im Skill kaizen beginnt mit dem Abgleich jeder LL-ID gegen countermeasures.md; einen genannten CM-Bezug erfasst `lessons add` erst, wenn die Maßnahme die neue LL-ID schon nennt (CM-S078-2); Rückfall an CM-S095-2 vermerkt.
  CM-Bezug: CM-S095-2

- **LL-S156-2 – Übertrag einer KRITISCH-Behebung mit einer Begründung verworfen, die eine vorhandene OBS widerlegte**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S155 (committet)
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: „begründet keine" in der Handliste, 4a7c88b2.jsonl:6897, nach dem letzten Compact 4a7c88b2.jsonl:4858; OBS-S153-3 kommt im ganzen Log 4a7c88b2 nicht vor; Prinzipien im Kontext; Fund in der Behandlungsprüfung der Retro, c604b8e3.jsonl:313)
  Was: In S155 wurde für LL-S151-2 (Speicher-Absturz der WSL-VM durch mutmut) der Übertrag der Parallelitäts- und Speichergrenze auf Stryker als 'begründet keine (60 Läufe seit 2026-11-18 ohne erfassten Absturz, ungeprüft am Log)' festgehalten und committet. OBS-S153-3 belegte zu dem Zeitpunkt schon zwei Stryker-Läufe, die wegen Speicherknappheit beendet wurden; keine der beiden Stryker-Konfigurationen setzte eine Parallelität (geprüft in S156).
  Warum: Gesucht wurde nach Abstürzen im Log, nicht nach allen Quellen zum selben Werkzeug (OBS, frühere LL) – Vollständige Zerlegung, Dimension Quellen.
  Behandelt: Poka-yoke in S156 – beide Stryker-Wrapper in Speichergruppe mit fester Parallelität, Gegenprobe parallel gelaufen; Rückfall an CM-S140-3 vermerkt.
  CM-Bezug: CM-S140-3

- **LL-S156-3 – Aussage eines Skills über ein Werkzeug ungeprüft in einen anderen Skill übernommen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Log c604b8e3 ohne Compact; Edit am Skill committing in c604b8e3.jsonl:2185, Nachprüfung am Code ab c604b8e3.jsonl:2199, vor dem Commit; Prinzipien im Kontext)
  Was: Im Skill committing begründete ich, dass ein Nachtrag an einer Maßnahme die Fall-ID behält, mit 'die Zählung braucht sie' – übernommen aus dem Skill kaizen ('Ohne ihn zählt retro_report.py den Rückfall nicht'). retro_report.load_cm las von einer Maßnahme nur Kopf, Metadaten und Problem; vor dem Commit nachgeprüft und korrigiert.
  Warum: Die Vorschrift eines Skills wurde als Beschreibung des Werkzeugs genommen (Eine Vorschrift beschreibt nicht die Praxis).
  Behandelt: korrigiert; Rückfall an CM-S064-1 vermerkt; begründet keine: kein zuverlässiger Fix (gefangen) – ginge nur als Anweisung, und die steht schon im Prinzip.
  CM-Bezug: CM-S064-1

- **LL-S156-4 – Gegenproben gebaut, die nicht hätten anschlagen können**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: PROZESSCODE
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Log c604b8e3 ohne Compact; Assertion nach dem Schreiben selbst gestrichen, c604b8e3.jsonl:751; Live-Probe wiederholt ab c604b8e3.jsonl:1585; Prinzipien im Kontext; CGP-gegenprobe gilt nur für Guards, zwei der drei Fälle waren Tests)
  Was: Drei Fälle in S156: Die erste Live-Probe der C#-Checks traf immutability nicht, weil der Check Zeilen mit new List<…> als lokale Instanziierung ausnimmt; ein Test las den Default-Parameter per inspect, unter mutmut aber sieht er die Original-Signatur; eine Assertion 2 * 8 < 22 konnte nie rot werden. Alle drei fielen beim Lesen der Ergebnisse auf und sind ersetzt (zweite Probe, Verhaltenstest mit Handgegenprobe, Assertion gestrichen).
  Warum: Der Aufbau folgte dem angenommenen Verhalten des Prüflings, nicht seinem gelesenen Code (Die Gegenprobe: vor dem Messen); die Regel griff erst nach dem Lauf.
  Behandelt: ersetzt; Rückfall an CM-S116-1 vermerkt; begründet keine: kein zuverlässiger Fix (gefangen) – ginge nur als Anweisung, und die steht schon im Prinzip.
  CM-Bezug: CM-S116-1
