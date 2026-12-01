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

## Session 158 – 2026-12-01

- **LL-S158-1 – Pflicht-Eintrag je Session gestrichen, Suche nach Abhängigen konnte den Zählcode nicht treffen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: DOKU
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Log 2263a3c7: Suche nur nach dem Wortlaut der Regel, ohne Treffer (2263a3c7.jsonl:731, :733); Befund des Gegenlesers 2263a3c7.jsonl:824; Prinzipien im Kontext; SCHUTZ ENTFERNT verworfen, weil vor dem Streichen gesucht wurde)
  Was: Beim Umbau auf das neue Format strich ich die Pflicht 'mindestens ein Eintrag je Session' und schrieb 'keine Defekte → kein Eintrag'. jenga_score.py zog die Sessions über die Überschriften in lessons_learned.md; ohne Pflicht-Eintrag wäre die Obergrenze des Retro-Auslösers still entfallen. Gefangen vor dem Commit.
  Warum: Ich suchte nur nach dem Text der Regel; der Zählcode enthält ihn nicht, die Suche hätte nie anschlagen können (Vor dem Ausgeben eines Prüfergebnisses fragen, ob die Prüfung hätte anschlagen können).
  Behandelt: korrigiert: der Retro-Auslöser zählt Sessions aus Git (77ba505); Rückfall an CM-S116-1 vermerkt; begründet keine: kein zuverlässiger Fix (gefangen) – ginge nur als Anweisung, und die steht schon im Prinzip.
  CM-Bezug: CM-S116-1

- **LL-S158-2 – Vorlage zum Wegfall der CM-Bezug-Pflicht nannte die Maßnahme nicht, die daran hing**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S158 (an den User)
  Gefunden durch: SELBST; durchgelassen von: Gegenleser zum Bauplan Stufe Code (zweifach)
  Tätigkeit: AUSSAGE
  Fehlgriff: SCHUTZ ENTFERNT
  Ursache: LÜCKE (geprüft: Log 2263a3c7: Vorlage 2263a3c7.jsonl:4231 ('Pflicht war er bisher nur wegen des Impact-Tags'), freigegeben :4249, bei der Gesamtprüfung vor a2892ae bemerkt (:5046); keine Regel verlangt, beim Entfernen einer Prüfung die Maßnahmen zu suchen, die sie als Mechanismus nennen; Schritt 2 des Gegenlesers prüft bestehende Regelungen nur allgemein)
  Was: Die Vorlage für Commit 2 sagte, die CM-Bezug-Pflicht bei KRITISCH/HOCH entfalle mit dem Impact-Tag. Dass CM-S078-2 genau diese Pflicht als Mechanismus hatte, stand nicht darin; der User gab auf dieser Grundlage frei. a2892ae ging mit der Lücke als vermerkter Abweichung hinein, 2bf8bdc gab CM-S078-2 nach Entscheidung des Users einen neuen Mechanismus.
  Warum: Ich prüfte, wozu die Pflicht im Code diente, nicht, welche Maßnahme sich auf sie stützt.
  Behandelt: eingedämmt in 2bf8bdc; begründet keine: Gewicht zu klein – in derselben Session eingedämmt, die Gesamtprüfung beim Commit fand es, die Retro prüft jede Maßnahme auf Wirksamkeit (vom User bestätigt).

- **LL-S158-3 – Rückfall-Regel aus der Erinnerung ausgelegt, Streichen von CM-Bezügen vorgeschlagen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S158 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: NICHT IM KONTEXT – KPR-reaktion (geprüft: Log 2263a3c7: Compact bei 2263a3c7.jsonl:5606, Vorschlag :6612 ('Im neuen Sinn ist das kein Rückfall'), KPR-reaktion erst bei :6910 wieder geladen, Korrektur :7295 vor dem Schreiben)
  Was: Ich schlug dem User vor, bei LL-S156-3 und LL-S156-4 die Zeile CM-Bezug zu streichen, weil es im neuen Sinn kein Rückfall sei. Falsch: Tritt die Situation ein, die eine Maßnahme verhindern soll, ist es ein Rückfall an ihr, auch bei einem gefangenen, erstmaligen Fall. Vor dem Schreiben korrigiert; c4f4345 trägt die Vermerke.
  Warum: Nach dem Compact legte ich die Regel aus der Erinnerung aus und verwechselte 'erstmals' auf der Ebene des Falls mit 'kein Rückfall' auf der Ebene der Maßnahme.
  Behandelt: korrigiert vor dem Schreiben (c4f4345); Rückfall an CM-S064-1 vermerkt; begründet keine: Gewicht zu klein – an die einmalige Umstellung der Alteinträge gebunden, ohne Folge.
  CM-Bezug: CM-S064-1

- **LL-S158-4 – Suchmuster für Retro-Commits ungeprüft dokumentiert und nach dem Bemerken liegen gelassen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S158 (committet)
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Log 2263a3c7: Muster mit 4550a7a in den Skill kaizen; erster Lauf 2263a3c7.jsonl:1920 traf 4550a7a; im Compact-Stand :2118 nur als Reibung notiert; behoben erst nach Befund B11 des Gesamt-Checks (:7148, Edit :7898); Prinzipien im Kontext)
  Was: Der Skill kaizen nannte git log --grep='^Retro ' als Quelle für die letzte Retro und für frühere Takt-Befunde. Das Muster traf auch 4550a7a (eine Rumpfzeile beginnt mit 'Retro '); die nächste Retro hätte ihr Fenster und den Netto-Zuwachs der Regeln an einem falschen Commit gemessen. Behoben in c4f4345 ('^Retro S[0-9]').
  Warum: Der Befehl ging ohne Lauf in den Skill (jeder dokumentierte Befehl ist eine Behauptung); als ich den Fehltreffer sah, notierte ich ihn, statt ihn sofort zu beheben.
  Behandelt: behoben in c4f4345; Rückfall an CM-S064-1 und CM-S133-2 vermerkt; Form der Reaktion entscheidet die Retro (im Kontext, nicht angewendet: weiterer Text ist keine Maßnahme).
  CM-Bezug: CM-S064-1

- **LL-S158-5 – Reste des alten Kaizen-Modells in Doku und Werkzeugtexten nach dem Umbau**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S158 (committet)
  Gefunden durch: REVIEW; durchgelassen von: Gesamtprüfung im Skill committing (sieht je Commit nur dessen Diff)
  Tätigkeit: DOKU
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-doku-referenzen (geprüft: Log 2263a3c7: Gesamt-Check über git diff 71f68fa..HEAD auf Anforderung des Users (2263a3c7.jsonl:6544), Befunde :7148, je am Text nachgesehen; Prinzipien im Kontext)
  Was: Nach vier Commits standen noch Reste des alten Modells: tracker.py und OBS-Header beschrieben OBS/LL nach der Zeitrichtung, process.md nannte einen Abgleich mit dem Prinzipien-Tupel, Kopf von countermeasures.md und CM-S116-1 die alte Musterauswertung, nfr.md eine überholte Fassung der Erfassungsregel, die Rückfall-Regel den gestrichenen Klassenbegriff, und für Defekte der Periode fehlte --session. Alles behoben in c4f4345.
  Warum: Geändert wurden die Stellen, die der Bauplan nannte; die übrigen, die auf das alte Modell verweisen, habe ich nicht gesichtet (Ändert man eine Stelle, prüfen, ob die referenzierenden mitgepflegt werden müssen).
  Behandelt: behoben in c4f4345; begründet keine: Gewicht zu klein – ein zusammenhängender Umbau über mehrere Commits kam seit S126 nur dieses eine Mal vor (geprüft: Commits je Session-Marke), vom User bestätigt.

- **LL-S158-6 – Gesamt-Check als eingeplante Stufe behauptet, ohne es zu prüfen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S158 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Log 2263a3c7: der User verlangte den Gesamt-Check (2263a3c7.jsonl:6544); der Fahrplan in konzept_kaizen_neu.md hat keine solche Stufe; Prinzipien im Kontext)
  Was: In der Vorlage zum Abschluss schrieb ich als Argument gegen das Erfassen von LL-S158-5: 'Der Gesamt-Check war als Stufe eingeplant'. Er war es nicht; der User hatte ihn verlangt. Der User hätte auf dieser Grundlage beinahe entschieden, den Defekt nicht zu erfassen; seine Rückfrage deckte es auf.
  Warum: Ich gab eine Erinnerung als Tatsache aus, ohne sie am Log oder am Fahrplan zu prüfen ('Unterstützt' ≠ 'beweist').
  Behandelt: korrigiert; Rückfall an CM-S064-1 vermerkt; Form der Reaktion entscheidet die Retro (im Kontext, nicht angewendet: weiterer Text ist keine Maßnahme).
  CM-Bezug: CM-S064-1

- **LL-S158-7 – Falscher Bezug beim Erfassen einer Beobachtung gesetzt**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: AUSFÜHRUNG
  Ursache: SONSTIGES (geprüft: Log 2263a3c7: obs add mit --bezug LL-S158-1, direkt danach in der Ausgabe von obs get bemerkt und entfernt; eine Regel für den Fall wäre sinnlos (Flüchtigkeit beim Zusammenstellen des Aufrufs), deshalb nicht LÜCKE)
  Was: OBS-S158-1 (Mutationslauf bricht bei ä/ß in einer Testparameter-ID ab) bekam Bezug: LL-S158-1, einen Defekt ohne Zusammenhang. Vor dem Commit entfernt.
  Warum: Beim Zusammenstellen des Aufrufs übernahm ich die zuletzt benutzte LL-ID, ohne zu fragen, ob ein Bezug besteht.
  Behandelt: entfernt; begründet keine: kein zuverlässiger Fix (gefangen) – ob ein Bezug inhaltlich passt, kann kein Werkzeug prüfen.
