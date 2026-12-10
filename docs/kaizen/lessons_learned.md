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

## Session 165 – 2026-12-10

- **LL-S165-1 – Folgen der Erfassungsgrenze nicht durch Vorlage und Bestand gezogen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: AUSSAGE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Prinzip, per SessionStart-Hook geladen (gilt als im Kontext))
  Was: Die Retro-Vorlage S165 schlug in Q3 die neue Erfassungsgrenze vor, ohne ihre Folgen zu nennen: Die Rückfallzahlen, mit denen Q1 begründet war, sanken durch Q3 in derselben Vorlage, und der Report-Punkt der Layer-Implementer sowie die Triage in implementing-scenario widersprachen ihr. Der Gegenleser fand es, die Vorlage wurde vor der Übergabe korrigiert.
  Warum: Zerlegt war der Vorschlag selbst, nicht wer die geänderte Regel noch liest und welche Zahlen derselben Vorlage an ihr hängen (Dimension Formen und Pfade).
  Behandelt: Vorlage korrigiert, Folgeänderungen umgesetzt; Rückfall an CM-S095-2 vermerkt, begründet beibehalten
  CM-Bezug: CM-S095-2

- **LL-S165-2 – Kostenneutralität des Prämissen-Modus ohne Beleg behauptet**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Prinzip, per SessionStart-Hook geladen (gilt als im Kontext))
  Was: Die Retro-Vorlage S165 nannte den neuen Gegenleser-Modus in Q1 kostenneutral, falls er den heutigen Lauf ersetzt. Der heutige Lauf hat ein Budget von 12 Aufrufen; der neue Modus prüft jede Sachprämisse, bei Dutzenden Prämissen je Vorlage. Der Gegenleser fand es; der Pilot misst jetzt die Kosten je Lauf und fährt einen Kontrolllauf auf die alten Defekte.
  Warum: Die Kosten wurden aus der Rolle des Agenten geschlossen, nicht aus seinem Budget und der Prämissenzahl einer echten Vorlage.
  Behandelt: Vorlage korrigiert (Kostenmessung und Kontrolllauf im Pilot von CM-S163-1); Rückfall an CM-S064-1 vermerkt, Reaktion ist die Verschärfung über CM-S163-1
  CM-Bezug: CM-S064-1

- **LL-S165-3 – Pilotaufbau ohne festen Commit-Stand der historischen Vorlagen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: AUSSAGE
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Prinzip, per SessionStart-Hook geladen (gilt als im Kontext))
  Was: Der in Q1 vorgeschlagene Pilot sollte Prämissen historischer Vorlagen (S160–S164) am Repo prüfen, ohne den damaligen Stand festzulegen. Eine damals falsche Prämisse kann am heutigen Stand wahr erscheinen; das Ergebnis x von 8 hätte nichts belegt. Der Gegenleser fand es; der Pilot ist je Fall auf den damaligen Commit festgelegt.
  Warum: Der Aufbau wurde nach Verfügbarkeit der Fälle gewählt, ohne zu fragen, ob er Treffer und Fehlschlag unterscheidbar zeigt.
  Behandelt: Pilotaufbau in CM-S163-1 korrigiert; Rückfall an CM-S116-1 vermerkt, begründet beibehalten
  CM-Bezug: CM-S116-1

- **LL-S165-4 – User-Anregung zur Erfassungsgrenze als jetzt zu beantwortende Frage gelesen**
  Quelle: User
  Stufe: DURCHGERUTSCHT seit S165 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: LÜCKE (geprüft: Keine Regel zur Lesart von Anregungen in User-Entscheiden; Session-Log S165, Antwort auf Q3)
  Was: Der User regte zu Q3 an, beim Rückblick zu fragen, ob selbst gefangene Fehler mechanisch verhinderbar wären und was effizienter ginge. Ich las das als Frage an mich, analysierte die 15 gelöschten Fälle und meldete Q3 als umgesetzt. Gemeint war eine Frage, die jeder Agent am Ende seiner Arbeit stellt; der User musste das zweimal klarstellen.
  Warum: Die Lesart wurde nicht gegen die Formulierung geprüft (könnte überlegt werden …) und nicht rückgefragt; die zweite Klarstellung (alle Agenten) folgte, weil auch die Nachbesserung zuerst nur den Orchestrator traf.
  Behandelt: Umgesetzt als Rückblick am Arbeitsende (KPR-arbeitsende) in closing-session, allen Agenten und Auftragsvorlagen; begründet keine Maßnahme: Gewicht zu klein – Einzelfall einer mehrdeutigen Formulierung, in derselben Session behoben

- **LL-S165-5 – CM-S078-2 als BEWÄHRT beurteilt, nur am engen Wirksamkeitskriterium**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPR-bewaehrt (geprüft: regelquellen S165 mit --anker KPR-bewaehrt bis zum Gegenlese-Auftrag: geladen per doc get zu Beginn der Retro)
  Was: Die Retro-Vorlage S165 schlug CM-S078-2 als BEWÄHRT vor, weil das Wirksamkeitskriterium erfüllt war. Der Problemtext der Maßnahme deckt aber genau die in S160 fünfmal aufgetretenen falsch zugeordneten Rückfälle ab. Mit BEWÄHRT wäre sie aus der Prüfung jeder Retro gefallen. Der Gegenleser fand es; die Maßnahme bleibt AKTIV.
  Warum: Geprüft wurde nur das Kriterium, nicht Problem und bekannte Grenzen derselben Maßnahme.
  Behandelt: begründet keine: Gewicht zu klein – erstmals, gefangen von der für Retro-Vorlagen fest eingeplanten Gegenlese; CM-S078-2 bleibt AKTIV
