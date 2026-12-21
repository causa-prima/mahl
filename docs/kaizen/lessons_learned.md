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

## Session 166 – 2026-12-14

- **LL-S166-1 – Empfehlungen zu rohem SQL und Infrastructure-Mutation ohne die bestehenden Regeln**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S166 (an den User)
  Gefunden durch: ANDERER AGENT
  Tätigkeit: AUSSAGE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – IMP-abschluss (geprüft: regelquellen f6c1d6fd --bis 4433: IMP-abschluss geladen (Z. 3635, invoked_skills); ARC-tech-stack nicht geladen – die Pflicht ‚Bestehende Regelung zuerst' lag vor, gesucht wurde nicht)
  Was: Zwei Empfehlungen an den User: Datenzugriff samt rohem SQL nur nach Server verschieben (architecture.md verbietet Raw SQL), und den nie mutierten Infrastructure-Code ‚vermerken' (DoD verlangt 100 % Mutation ohne Ausnahme). Der Gegenleser fing beides vor der Entscheidung.
  Warum: Die Empfehlungen entstanden als Antwort auf Rückfragen des Users; die Suche nach bestehender Regelung (ADRs, Guideline, Konfiguration) unterblieb, weil die Frage nicht als Triage-Punkt wahrgenommen wurde.
  Behandelt: Rückfall an CM-S163-1 vermerkt; Empfehlungen korrigiert vor der User-Entscheidung
  CM-Bezug: CM-S163-1

- **LL-S166-2 – Datenzugriff mit rohem SQL in Infrastructure, entgegen Tech-Stack- und Strukturregel**
  Quelle: Subagent
  Stufe: DURCHGERUTSCHT seit S153 (committet)
  Gefunden durch: USER; durchgelassen von: Review-Loops S153 und S154
  Tätigkeit: PRODUKTCODE
  Fehlgriff: REGEL VERFEHLT
  Ursache: NICHT IM KONTEXT – ARC-tech-stack (geprüft: regelquellen 0055227d --agent a35da4d8 --bis 180 und fd98f729 --agent a4847a9a --bis 74: ARC-tech-stack und ARC-projekt-struktur in beiden Backend-Subagenten nicht geladen (nur genannt im Anhang instructions))
  Was: PlannedRecipeExtensions (ON CONFLICT, S153) und ShoppingListExtensions (INSERT … SELECT, S154) lagen mit rohem SQL in Infrastructure; ihr Kommentar berief sich auf ADR-S153-1 und ADR-S105-2, die zum Ort nichts sagen. Die Logik blieb dadurch ohne Mutationstest (siehe LL-S166-3).
  Warum: Die Backend-Subagenten lesen die C#-Guidelines, aber nicht architecture.md; die Regeln ‚kein Raw SQL' und ‚Infrastructure nur Entities und DbContext' erreichten sie nicht, und die Reviews meldeten es nicht.
  Behandelt: Behoben S166: Datenzugriff per LINQ nach Server (ADR-S166-2); qa-check --layer backend lässt in Infrastructure nur noch eine Allowlist zu (ADR-S166-3) – die Ablage ist damit mechanisch gesperrt; das Raw-SQL-Verbot bleibt Regel ohne Mechanismus, begründet: erster Fall

- **LL-S166-3 – Infrastructure seit der Projektaufteilung nie mutiert, Aussage ‚100 % Mutation' falsch**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S159 (committet)
  Gefunden durch: SELBST
  Tätigkeit: PRODUKTCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: LÜCKE (geprüft: Kein Regelort verlangte, dass ein neues Projekt in den Mutationsumfang aufgenommen oder sein Ausschluss begründet wird (gesucht: nfr.md, dev-workflow.md DEV-mutation-testing, ADRs mit Tag mutation); d3dcc25 nannte den Ausschluss nur als Nachteil des Solution-Modus)
  Was: Stryker lief nur über das Server-Projekt. Infrastructure bekam ab S159 fünf Dateien mit Logik (~150 Zeilen), darunter die Vergleichslogik des Abhakens; jede Übergabe meldete trotzdem 100 %.
  Warum: Bei der Abspaltung enthielt Infrastructure nur ohnehin ausgeschlossene Dateien; dass später Logik dorthin wandern könnte, prüfte niemand, und die Grenze stand nirgends.
  Behandelt: Behoben S166: Grenze als ADR-S166-3 festgeschrieben, qa-check --layer backend prüft eine Allowlist für Infrastructure (Gegenprobe und mutmut --ratchet), Logik nach Server verlegt und dort mutiert

- **LL-S166-4 – Frontend-Stryker-Wrapper meldete bei Startfehler den Score eines alten Reports**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit ? (committet)
  Gefunden durch: SELBST
  Tätigkeit: PROZESSCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: SONSTIGES (geprüft: Entstehung nicht am Log prüfbar: Die Prüfung ‚Report vorhanden' stammt spätestens aus S129 (c154690, Paketumzug, der Code bestand davor); welche Regeln damals geladen waren, ist ohne die ursprüngliche Session nicht zuzuordnen – seit ? aus demselben Grund)
  Was: StrykerJS startete nicht (fehlender systemd-User-Bus); der Wrapper fand den Report des vorigen Laufs, zeigte dessen ‚100 %' und endete nur am Exit-Code mit 1. Subagenten rufen den Wrapper auch direkt auf; qa-check fängt es nur mit 120 s Toleranz.
  Warum: Der Wrapper prüfte, ob ein Report da ist, nicht ob er aus diesem Lauf stammt; der Fall ‚Lauf startet gar nicht' war nie gebrochen worden.
  Behandelt: Behoben S166: Report-Ordner vor dem Lauf leeren, Test über main(), Gegenprobe, mutmut --ratchet; Rückfall an CM-S116-1 vermerkt
  CM-Bezug: CM-S116-1

- **LL-S166-5 – Vier Tests, die im Fehlerfall nicht rot würden, durch das Test-Review gelassen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW; durchgelassen von: Test-Review (IMP-test-review) bzw. eigener E2E-Entwurf
  Tätigkeit: PRODUKTCODE
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen f6c1d6fd --bis 622: KPI-kommunikation geladen (Z. 7, SessionStart), IMP-test-review geladen (Z. 51, Skill); --bis 1441 nach dem Compact ebenso (Z. 1164, 1155))
  Was: US-303 run-1: E2E-Wartebedingung und Navigationsschritt ohne Prüfung (beide eigene), toBeEnabled auf einem div und Server-Sortierung mit schon alphabetischen Testdaten (beide vom Subagenten, von mir freigegeben). Review-Runden 1–3 fanden sie; je eine weitere Runde und Subagenten-Fixes.
  Warum: Beim Schreiben und Freigeben wurde nicht gefragt, wie der Test aussähe, wenn das Verhalten fehlt; die Gegenprobe kam erst über die Auditoren.
  Behandelt: Alle vier im Review-Loop behoben; Rückfall an CM-S116-1 vermerkt
  CM-Bezug: CM-S116-1

- **LL-S166-6 – Doppelter Test-Helfer im Review als Geschmack eingestuft, obwohl Duplikate eine Regel sind**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW; durchgelassen von: Zusammenführen der Findings in Review-Runde 1
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: REGEL VERFEHLT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – RVC-finding-klassen (geprüft: regelquellen f6c1d6fd --bis 1441: RVC-finding-klassen geladen (Z. 1313, Skill review-code))
  Was: Das eigene Warte-Konstrukt im Komponententest neben dem vorhandenen gate() blieb in Runde 1 als Geschmack stehen; Runde 3 meldete es erneut, erst dann umgesetzt.
  Warum: Eingestuft nach Wirkung (‚keine konkrete Folge') statt nach der Tabelle, die Duplikate ausdrücklich als Regel zählt.
  Behandelt: Behoben in Runde 3 (gate() nach src/test/ gehoben); begründet keine Maßnahme: erster Fall seit Einführung der Finding-Klassen (lessons list --anker RVC-finding-klassen: keine Treffer)

- **LL-S166-7 – Typfehler im Komponententest erst nach der Test-Freigabe bemerkt**
  Quelle: Subagent
  Stufe: GEFANGEN
  Gefunden durch: AUTOMATIK; durchgelassen von: TEST-REVIEW-Signal des Frontend-Subagenten
  Tätigkeit: PRODUKTCODE
  Fehlgriff: UNGEPRÜFT
  Ursache: LÜCKE (geprüft: frontend-layer-implementer.md verlangte vor TEST-REVIEW weder Typcheck noch ESLint der Testdateien (Diff dieser Session ergänzt den Schritt))
  Was: Der Frontend-Subagent meldete TEST-REVIEW, bevor Typcheck und Lint der Testdatei liefen; die Typfehler fielen erst danach auf, die freigegebene Testdatei musste nachträglich geändert und neu freigegeben werden.
  Warum: Die Agent-Definition sah die Prüfung erst nach GREEN vor.
  Behandelt: Agent-Definition ergänzt: vor TEST-REVIEW Typcheck und ESLint der Testdateien (S166, Triage-Entscheid des Users)

- **LL-S166-8 – Auftrag nannte git diff für eine ungetrackte Datei**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: AUFTRAG
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – IMP-test-review (geprüft: regelquellen f6c1d6fd --bis 622: IMP-test-review geladen (Z. 51); der Abschnitt nennt für neue Dateien git diff --no-index /dev/null <datei>)
  Was: Ein Auditor-Auftrag verwies für die neue E2E-Spec auf git diff; der zeigt ungetrackte Dateien nicht. Der Auditor meldete es und las die Datei direkt.
  Warum: Den Auftrag aus der Liste geänderter Dateien geschrieben, ohne neue von geänderten zu trennen.
  Behandelt: begründet keine: Gewicht zu klein, der Empfänger fing es ohne Folge

- **LL-S166-9 – Tipp-Fläche der Einkaufslisten-Kachel deckte nicht die ganze Kachel**
  Quelle: Subagent
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: PRODUKTCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: SONSTIGES (geprüft: nicht am Subagenten-Log untersucht – Gewicht zu klein; der freigegebene UI-Entwurf nannte die ganze Kachel als Tipp-Fläche)
  Was: Der ListItemButton füllte die Kachel nicht aus; ein Tipp an den Rand hakte nicht ab. Ein Review-Auditor meldete es, ein Fix-Subagent behob es (`height: '100%'` am Button der Kachel, ShoppingListPage.tsx).
  Warum: Die Komponententests prüfen per Rolle und Name, nicht die Ausdehnung; die Lücke war nur im Browser sichtbar.
  Behandelt: begründet keine: Gewicht zu klein, im Review-Loop behoben

- **LL-S166-10 – Übernehmen lud die Rezeptzutaten vor Beginn der Transaktion**
  Quelle: Subagent
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: PRODUKTCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: SONSTIGES (geprüft: nicht am Subagenten-Log untersucht – Gewicht zu klein; der Auftrag nannte ‚in derselben Transaktion laden' (Auftragsvorlage im Scratchpad der Session))
  Was: Beim Umbau des Datenzugriffs (ohne rohes SQL) lud der Backend-Subagent die benötigten Zutaten vor der Transaktion; ein gleichzeitiges Vormerken hätte zwischen Laden und Ersetzen eine veraltete Liste erzeugen können. Review-Runde 5 meldete es.
  Warum: Laden und Schreiben wurden als getrennte Schritte gebaut; dass das Laden zur Konsistenz gehört, stand nur im Auftrag.
  Behandelt: begründet keine: Gewicht zu klein, im Review-Loop behoben

## Session 167 – 2026-12-14

- **LL-S167-1 – Fixtures als readonly typisiert behauptet, ohne die Typen anzusehen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S167 (an den User)
  Gefunden durch: ANDERER AGENT; durchgelassen von: Abwägung auf Nachfrage des Users (kein Gegenlesen vorgesehen)
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen 91b0503b --bis 1828: KPI-kommunikation geladen (Z. 8, SessionStart))
  Was: In der Abwägung zu immutable-data in Tests stand, die geteilten Testdaten seien readonly typisiert und der Compiler schütze sie; dazu 7 statt 5 betroffene Dateien. Der User entschied darauf. Tatsächlich hatten 8 Modul-Fixtures abgeleitete, veränderliche Typen; ohne die Regel wäre ihre Mutation unbemerkt geblieben.
  Warum: Die Prämisse wurde aus der Erwartung abgeleitet, nicht an den Fixtures nachgesehen; die Kennzeichnung „abgeleitet, nicht als Experiment geprüft“ verdeckte, dass gar nichts angesehen war.
  Behandelt: Vor der Umsetzung korrigiert, User entschied neu (Regel für Modul-Variablen, Fixtures readonly, per Probe und tsc-Gegenprobe belegt); Rückfall an CM-S163-1 vermerkt
  CM-Bezug: CM-S163-1

- **LL-S167-2 – Test-Review gab einen Warte-Schritt frei, der schon vor der Antwort erfüllt war**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW; durchgelassen von: Test-Review (IMP-test-review)
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen 91b0503b --bis 1360 (Freigabe-Anker run-3): KPI-kommunikation geladen (Z. 8, SessionStart), IMP-test-review geladen (Z. 1097, Skill))
  Was: US-303 run-3: Freigegebener Komponententest prüfte nach eierGate.open() sofort, dass die Liste nicht neu geladen wurde – erfüllt, bevor die Antwort wirken konnte; ein Neuladen nach der letzten Antwort wäre durchgerutscht. Zwei Review-Auditoren fanden es unabhängig; behoben mit Warten auf isMutating/isFetching 0.
  Warum: Die Freigabe prüfte Deckung, Full-State und Testdaten je Punkt, fragte aber nicht, ob der Schritt ohne das Verhalten anders ausgefallen wäre. Wiederholung von LL-S166-5.
  Behandelt: Im Review-Loop behoben; Rückfall an CM-S116-1, CM-S101-1 und CM-S070-1 vermerkt; User-Entscheid: Retro wählt die Form (entworfener Prüfpunkt vom Gegenleser verworfen, Material an CM-S116-1)
  CM-Bezug: CM-S116-1

## Session 168 – 2026-12-15

- **LL-S168-1 – Triage-Vorlage ohne Blick in Feature-Kopf und Szenario**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S168 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log S168: Block Kommunikation per SessionStart:compact-Hook injiziert; die Grenzen im Feature-Kopf und das Szenario „Einen Eintrag abhaken“ erst nach der ersten Triage-Frage gelesen (grep/sed danach))
  Was: Abschluss-Triage US-303 run-4: (a) Option „als Bekannte Grenze in den Feature-Kopf“ für den gescheiterten neueren Tipp, obwohl der Feature-Kopf den Fehlschlag schon als Grenze führt; (b) Empfehlung „Kopf-Regel ergänzen“ für TapRightAfterGenerate mit der Prämisse, kein Szenario decke den Fall – das Szenario „Einen Eintrag abhaken“ trägt ihn. Der User entschied nicht darauf, sondern verlangte Abläufe; dabei fiel beides auf, Vorlage und Empfehlung wurden korrigiert.
  Warum: Die Prämissen kamen aus den Auditor-Berichten und der eigenen Zusammenfassung; geprüft wurde nur, was die Optionen umsetzen würden, nicht, ob die Spec den Fall schon regelt.
  Behandelt: Rückfall an CM-S163-1 vermerkt; korrigierte Vorlage dem User vorgelegt, er entschied neu
  CM-Bezug: CM-S163-1

- **LL-S168-2 – Texte, die nur das Abhaken nennen, nach der Erweiterung auf das Zurückholen stehen gelassen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: DOKU
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-doku-referenzen (geprüft: Session-Log S168: Block Doku & Referenzen per SessionStart-Hook injiziert; Architektur-Check und Fix-Aufträge nannten keine Suche nach Stellen, die die Einschränkung auf das Abhaken beschreiben)
  Was: US-303 run-4 erweiterte das Abhaken um das Zurückholen. Stehen blieben: der Satz in ADR-S166-1, ein Tipp werde nach CheckedAt übernommen (von mir in S168 nur halb relativiert), der DTO-Kommentar „statt … abzuhaken“, der Kachel-Absatz der UX-Guideline („eine offene Kachel ist antippbar“) und Titel/Problem von TD-S166-2. Code-Qualitäts-, Funktions- und UX-Auditor fanden sie in Runde 1 und Runde 2; alle vor dem Commit korrigiert.
  Warum: Ersetzt wurden die bekannten Stellen (Hook, Service, Endpoint, DTO-Name); nach Texten, die die alte Einschränkung nur beschreiben, wurde nicht gesucht.
  Behandelt: behoben im Abschluss-Commit S168; Rückfall an CM-S161-1 vermerkt
  CM-Bezug: CM-S161-1

- **LL-S168-3 – Zwei freigegebene Komponententests unterschieden ihren Fehlerfall nicht**
  Quelle: Subagent
  Stufe: GEFANGEN
  Gefunden durch: REVIEW; durchgelassen von: Test-Review des Orchestrators
  Tätigkeit: PRODUKTCODE
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log S168: Gegenproben in Review-Runde 1 – mit „last !== undefined“ statt „last?.status === 'pending'“ im Hook blieben 27 Tests grün, mit „: item.checkedAt“ im Test-Fake ebenso; das Prinzip „Die Gegenprobe“ war beim Orchestrator per Session-Start injiziert, beim Subagenten ungeprüft)
  Was: US-303 run-4, Frontend: Kein Test trennte „Überlagerung nur für den ausstehenden letzten Tipp“ von „Überlagerung für jeden letzten Tipp“, und das Test-Fake hielt einen Stand, den kein Test vom gespeicherten unterschied. Das Test-Review gab den Batch frei; Review-Runde 1 fand beides per Gegenprobe, ein Frontend-Fix-Subagent ergänzte die Tests (Übernehmen nach Tipps auf dem Gerät; Neuladen im Zurückhol-Test).
  Warum: Die Tests wurden nach den Szenarien gebaut, nicht nach den Fehlern, die sie unterscheiden müssen; das Test-Review prüfte Spec-Deckung je Assertion, nicht den Gegenzustand.
  Behandelt: behoben im Review-Loop S168; Rückfall an CM-S116-1 vermerkt (Formfrage liegt bei der Retro)
  CM-Bezug: CM-S116-1

- **LL-S168-4 – gcTime-Lücke als Schuld vereinbart, obwohl sie die eben gewählte Kopf-Regel verletzt**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: REGEL VERFEHLT
  Ursache: SONSTIGES (geprüft: Session-Log S168: PLANUNG des Frontend-Subagenten empfahl „G1 (KISS): Standard lassen und die Lücke als TD erfassen“, meine Antwort stimmte zu; die Kopf-Regel „Auch das Gerät zeigt den zuletzt getippten Zustand“ hatte der User kurz zuvor in derselben Session gewählt – die Regel war im Kontext, sie steht aber nur im Feature-Kopf, ohne Doku-Anker)
  Was: US-303 run-4: Hängt ein älterer Tipp länger als die Default-gcTime (5 min), räumt React Query den beendeten neueren Tipp weg, und der ältere gälte wieder als der letzte – die Kachel zeigte dann nicht den zuletzt getippten Zustand. Als „vereinbarte Lücke“ für die Triage vorgesehen; der Funktions-Auditor stufte sie in Runde 1 als Defekt gegen die Kopf-Regel ein, ein Fix-Subagent setzte gcTime auf Infinity und ergänzte den Test.
  Warum: Die Empfehlung KISS des Subagenten wurde als Abwägung zwischen zwei zulässigen Formen behandelt; dass eine der beiden die vom User entschiedene Regel bricht, wurde bei der Zustimmung nicht gegengeprüft.
  Behandelt: behoben im Review-Loop S168 (gcTime: Infinity, Test mit drei Tipps über fünf Minuten); begründet keine Maßnahme: einmaliger Fall, die Regel stand im Kontext und der Review-Loop fing ihn vor dem Commit

- **LL-S168-5 – Test-Review ließ zwei szenario-getriebene Backend-Tests ohne US-Tag führen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: REGEL VERFEHLT
  Ursache: SONSTIGES (geprüft: Session-Log S168: Korrektur K1 im Test-Review des Backend-Batches, in Runde 1 vom Test-Qualitäts-Auditor mit dem Guard von ADR-S106-3 widerlegt (Auftrag BA: „Damit kippe ich meine Korrektur K1“); ADR-S106-3 stand im Volltext im Spawn-Auftrag, also im Kontext – Grund der Fehlentscheidung im Log nicht nachgelesen)
  Was: US-303 run-4, Backend: Im Test-Review verlangte ich, zwei Integrationstests als Kopf-Regel-Tests ohne US-Tag zu führen, obwohl sie Szenario-Verhalten prüfen („Einen abgehakten Eintrag zurückholen“, „Ein erneut abgehakter Eintrag steht … wieder zuerst“). Nach ADR-S106-3 sind US-Tag und Szenario dann Pflicht. Runde 1 fand es; ein Fix-Subagent gab beiden Tests US-Tag, Szenario-Daten und Spec-Verweis.
  Warum: Die Abgrenzung „Vertrag aus dem Feature-Kopf“ gegen „Szenario-Verhalten“ wurde nach der Testform entschieden (Integrationstest einer Kopf-Regel-Mechanik), nicht nach dem geprüften Verhalten.
  Behandelt: behoben im Review-Loop S168; begründet keine Maßnahme: erster Fall dieser Art seit ADR-S106-3 Kategorie 3 (Suche: lessons list, grep US-Tag/ADR-S106-3 ohne Treffer), Review-Runde 1 fing ihn

- **LL-S168-6 – Kopf-Regel „kein Toast, kein Ladezustand“ ohne Vermerk für den Zurückhol-Lauf**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S164 (committet)
  Gefunden durch: REVIEW; durchgelassen von: Architektur-Check run-4 (Gate-Ausgabe zeigte die Regel nicht)
  Tätigkeit: DOKU
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: LÜCKE (geprüft: git log -S 'Komponententest · run-1, run-3' → 73f8afe (Gherkin-Workshop US-303, S164); check-atdd-gate gibt nur Kopf-Regeln mit dem Lauf im Vermerk aus, ein Abgleich Regeltext ↔ Läufe existiert nicht (geprüft: Gate-Ausgabe run-4 ohne diese Regel))
  Was: features/shopping-lists-us-303.feature: Die Kopf-Regel „Abhaken und Zurückholen zeigen keinen Toast und keinen Ladezustand“ trug den Vermerk „→ Komponententest · run-1, run-3“, obwohl das Zurückholen erst in run-4 entsteht. Das Gate gab sie für run-4 nicht aus, der Lauf baute keinen Test dafür; der Funktions-Auditor fand die Lücke in Runde 1. Vermerk um run-4 ergänzt, Test nachgezogen.
  Warum: Beim Clustering im Workshop wurde der Vermerk nach den Läufen gesetzt, die das Abhaken bauen; dass der Regeltext auch das Zurückholen nennt, ging dabei nicht in die Laufliste ein.
  Behandelt: behoben im Review-Loop S168 (Vermerk run-4, Komponententest); begründet keine Maßnahme: erster Fall, eine Prüfung Regeltext gegen Läufe bräuchte Sprachverständnis

- **LL-S168-7 – Antworten des Zurückholens (204 ohne Eintrag, 400 ohne Zeitpunkt) zunächst nur fürs Abhaken getestet**
  Quelle: Subagent
  Stufe: GEFANGEN
  Gefunden durch: REVIEW; durchgelassen von: Test-Review des Orchestrators
  Tätigkeit: PRODUKTCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: SONSTIGES (geprüft: Session-Log S168: Runde 1 meldete es vierfach (Sicherheit, Code-Qualität, Testqualität, Funktion); ADR-S168-1 legt für …/uncheck dieselben Antworten fest – Ursache im Subagenten-Log nicht geprüft)
  Was: US-303 run-4, Backend: Die Tests „Zutat nicht auf der Liste → 204, nichts ändert sich“ und „tappedAt fehlt → 400“ liefen nur gegen …/check. Weil beide Routen denselben Code teilen, blieb Stryker bei 100 %; eine Abweichung nur der neuen Route wäre unbemerkt geblieben. Ein Fix-Subagent machte beide Tests zur Theory über check und uncheck; die Gegenprobe (uncheck auf 404) wurde rot.
  Warum: Der Batch testete das Neue (Zurückholen) über die Szenarien und die Kopf-Regeln, die Antworten aus ADR-S168-1 galten als schon durch die Abhak-Tests gedeckt – gedeckt war aber nur der gemeinsame Code, nicht die Route.
  Behandelt: behoben im Review-Loop S168; begründet keine Maßnahme: Mutationstest sieht geteilten Code als gedeckt, das ist Werkzeuggrenze; das Review fing es

- **LL-S168-8 – Code-Kommentar behauptete „nur“ eine Ursache, warum Gerät und Server auseinanderlaufen**
  Quelle: Subagent
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: PRODUKTCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: SONSTIGES (geprüft: Session-Log S168: Funktions-Auditor Runde 2 belegte den zweiten Fall (gleicher Zeitpunkt, vertauschte Ankunft) am Server-Vergleich „ChangedAt <= tappedAt“; Ursache im Subagenten-Log nicht geprüft)
  Was: Client/src/domain/shoppingList.ts, Kommentar an lastTapOn: Das Gerät weiche vom Server „nur ab, wenn die Uhr zwischen zwei Tipps rückwärts springt“. Ein zweiter Fall fehlte: zwei Tipps mit demselben Zeitpunkt, die vertauscht ankommen. Korrigiert im Kommentar und in ADR-S168-1.
  Warum: Die Abweichung wurde aus der Richtung der Uhr abgeleitet, ohne den Gleichstand des Server-Vergleichs als eigenen Fall zu betrachten.
  Behandelt: behoben im Review-Loop S168; begründet keine Maßnahme: Allaussage in einem Kommentar, ohne Verhaltensfolge, vom Review vor dem Commit gefangen

## Session 169 – 2026-12-17

- **LL-S169-1 – Tracker-Vorprüfung wies td … --faellig jetzt immer ab**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S152 (in Betrieb)
  Gefunden durch: SELBST; durchgelassen von: test_jede_geschriebene_datei_geht_durch_die_pruefkette – nutzte genau diesen Befehl, aber mit attrappierter Prüfkette
  Tätigkeit: PROZESSCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Commit e900762 (S152): Docstring von tracker_diff.edit_pruefungen nennt die Einschränkung 'sieht die Prüfung der einen die andere noch im alten Stand' als hingenommen; der einzige Test mit einem Zwei-Datei-Befehl ersetzte collect_reasons durch eine Attrappe. S169 am echten Repo nachgerechnet: td set TD-S044-1 --faellig 'jetzt – Probe' --done … → TD-Format-Befund 'steht nicht in docs/AGENT_MEMORY.md'.)
  Was: Die Vorprüfung (bis S168 im Mod tracker-diff, seit S169 im Bash-Guard) wies jeden td-Befehl mit --faellig jetzt ab: Das Werkzeug schreibt den Prioritäten-Punkt in AGENT_MEMORY mit, die TD-Prüfung las AGENT_MEMORY aber im alten Stand von der Platte. Ob es seit S152 live auftrat: ungeprüft.
  Warum: Die Einschränkung war erkannt und als hingenommen dokumentiert, ihre Folge aber nicht für die Befehle durchgerechnet, die tatsächlich zwei Dateien schreiben – genau einer davon ist td … jetzt, und gerade dessen Prüfung verlangt die zweite Datei.
  Behandelt: Fix S169 (uncommittet): edit_pruefungen lässt jede Prüfung die übrigen geschriebenen Dateien im neuen Stand lesen; Tests test_jetzt_samt_prioritaet_besteht_die_vorpruefung und Gegenprobe test_ohne_mitgeschriebenen_punkt_bleibt_jetzt_gesperrt gegen den festen Testbestand.

- **LL-S169-2 – Duplikate in Tests erneut als Geschmack gesammelt statt im Lauf behoben (Wiederholung von LL-S166-6)**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT; durchgelassen von: Zusammenführen der Findings in den Lauf-Reviews von US-303 run-2/3 und run-4
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: REGEL VERFEHLT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – RVC-finding-klassen (geprüft: per git log -S auf tech-debt.md kamen die Funde in den Design-Review-Sammeleintrag mit 17f3e58 und 441bcca, also nach LL-S166-6 (adf7a0d); RVC-finding-klassen: ‚Duplikate … sind Regeln, kein Geschmack‘, Weg umsetzen (review-code/SKILL.md Z. 176))
  Was: Drei Test-Duplikate (Abhak-Ablauf zweimal aufgebaut, afterEach dreifach, Zurückholen-Given/When doppelt) landeten als Geschmack im Sammel-Eintrag fürs Design-Review statt im Lauf behoben zu werden; einer mit eigenmächtiger Schwelle ‚Helfer, sobald ein dritter Nutzer kommt‘. Folge: Aufräumen um mehrere Läufe verschoben; behoben im Design-Review US-303 (S169), gefunden durch design-auditor und gegenleser.
  Warum: Wie bei LL-S166-6 nach Wirkung (‚keine konkrete Folge‘) statt nach der Klassentabelle eingestuft; die Sammelstelle für Geschmack nahm die Funde ohne Rückfrage auf.
  Behandelt: Behoben im Design-Review US-303 (S169); Maßnahme CM-S169-1 (Wortlaut RVC-finding-klassen geschärft, User-Entscheid)

- **LL-S169-3 – Story-Zeile US-401 mit Zusatz im Phasen-Tag – Agenda-Modul next-run fiel aus**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S164 (committet)
  Gefunden durch: AUTOMATIK
  Tätigkeit: DOKU
  Fehlgriff: AUSFÜHRUNG
  Ursache: LÜCKE (geprüft: git log -S: Zeile ‚[OBSOLET – aufgelöst in US-303]‘ kam mit 73f8afe (S164); Format ‚- US-NNN (Titel) [PHASE]‘ steht nur in der Meldung von prozesscode/next_run.py, in keiner Doku (grep docs/, Skills); Warnung in keinem Session-Log S164–S168, erst S169 (grep über die Logs))
  Was: Die Inhaltszeile von US-401 trug einen Zusatz im Phasen-Tag; next_run.py liest ihn nicht, das Agenda-Modul next-run fiel aus. Folge erst in S169 sichtbar (vermutlich weil das Modul die Zeile erst nach Abschluss der Phase SKELETON liest – ungeprüft); ohne Schaden davor.
  Warum: Beim Grabstein für US-401 die Begründung in die Klammer geschrieben statt nur in die Detailzeile; das Format prüft niemand beim Edit.
  Behandelt: Behoben in 656975d; begründet keine: Gewicht zu klein – latent, ohne Schaden, von der Agenda selbst gemeldet, erster Fall (lessons list DOKU/AUSFÜHRUNG: keine Treffer)
