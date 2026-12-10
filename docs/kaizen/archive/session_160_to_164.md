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

## Session 160 – 2026-12-03

- **LL-S160-1 – Takt-Urteil „passend“ aus korrekter Auslösung abgeleitet**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S160 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: ANDERE GRÖSSE
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KZN-takt (geprüft: Vorlage 953d2ef2.jsonl:1394 „T1 Takt: passend. Der Auslöser überschritt die Schwelle in S159, die Retro kam eine Session später“; Skill kaizen samt KZN-takt geladen bei :94, kein Compact dazwischen; Rückfrage des Users :1435)
  Was: Die Retro-Vorlage meldete den Takt als „passend“ und belegte das damit, dass der Auslöser wie definiert ausgelöst hatte. Gefragt war, ob die Retro zu diesem Zeitpunkt nötig war; nach den Kriterien des Schritts war sie zu früh (6 Defekte je Session gegen einen Auslöser, der auf rund 2 geeicht ist).
  Warum: Statt der Kriterien aus KZN-takt (was hätte früher beschlossen werden sollen, welche Schritte liefen leer) wurde die korrekte Funktion des Auslösers berichtet – eine Ersatzgröße für die Zielgröße.
  Behandelt: korrigiert in der Vorlage (Takt: zu früh, Mindestzahl 5 Sessions eingeführt); Rückfall an CM-S127-1 vermerkt, begründet beibehalten: die Regel stand im geladenen Skill
  CM-Bezug: CM-S127-1

- **LL-S160-2 – Eigene Ableitung als geltende Regel ausgegeben**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S160 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: 953d2ef2.jsonl:1394 „Die geltende Regel verlangt dann einen Fehlgriff“; Korrektur :1733 nach der Bitte des Users, S2b genauer zu erklären (:1435); Prinzipien eingespielt)
  Was: In der Retro-Vorlage (S2b) stand, die geltende Regel verlange bei eigenem Prozesscode einen Fehlgriff statt der Ursache WERKZEUG. Eine solche Regel gab es nicht ausdrücklich; es war ein Schluss aus zwei Definitionen. Die Empfehlung „durchsetzen“ stützte sich darauf.
  Warum: Ein eigener Schluss wurde als Vorschrift formuliert, ohne an der Quelle nachzusehen, ob sie ihn ausdrücklich trägt.
  Behandelt: in der Erklärung an den User korrigiert, bevor er entschied; der User entschied auf der korrigierten Grundlage (durchsetzen); Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1

- **LL-S160-3 – Agenda-Test hing vom live geänderten Repo ab**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S129 (in Betrieb)
  Gefunden durch: SELBST
  Tätigkeit: PROZESSCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: LÜCKE (geprüft: test_die_bloecke_zusammen_ergeben_die_gesamtausgabe rendert die Agenda zweimal aus dem echten Repo, der Block Arbeitsbaum ruft git status (geprüft: Code); zwei parallele coverage-run nachgestellt, einer rot an genau diesem Test (geprüft: Lauf); seit: frühester Commit im heutigen Pfad c154690, ältere Pfade nicht verfolgt; keine Regel verlangt, dass Tests vom Stand des echten Repos unabhängig sind)
  Was: Liefen zwei Testläufe parallel (zwei coverage-run in einem Skript), wurde einer rot: Der Test verglich zwei Sichten der Agenda, zwischen denen der andere Lauf den Arbeitsbaum änderte. Der Wrapper meldete „Testlauf rot“, obwohl die Zusammensetzung stimmte.
  Warum: Der Test las den echten Repo-Stand zweimal und nahm an, dass er sich dazwischen nicht ändert; parallele Läufe kamen beim Bau nicht vor.
  Behandelt: behoben in diesem Session-Commit: beide Sichten lesen denselben eingefrorenen Git-Stand, Gegenprobe (wechselnde Quelle grün, ohne Einfrieren rot), zwei parallele coverage-run grün; begründet keine Maßnahme: Gewicht zu klein – ein Test, nur bei parallelen Läufen, Folge ein Fehlalarm ohne bleibenden Schaden (Retro S165)

- **LL-S160-5 – Bash-Hook lehnte pytest mit Pfad in Hochkommas ab**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S129 (in Betrieb)
  Gefunden durch: SELBST
  Tätigkeit: PROZESSCODE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: LÜCKE (geprüft: Hook mit JSON auf stdin: python3 -m pytest 'tests/test_session_agenda.py' → deny, ohne Hochkommas → allow (geprüft: Lauf); Muster ^python3\s+-m\s+pytest\s+tests/ (geprüft: Code); seit: frühester Commit im heutigen Pfad c154690, ältere Pfade nicht verfolgt; die quotierte Form kam erst mit Code Mode auf, zur Bauzeit verlangte keine Regel, sie abzudecken)
  Was: In Code Mode wurde ein pytest-Aufruf abgelehnt, weil der als Wert übergebene Testpfad in einfachen Hochkommas stand; ebenso hätte es den Runner python3 'tests/…' getroffen, in beiden Allow-Listen (Hauptagent und Auditoren).
  Warum: Die Allow-Regeln kannten nur die Schreibweise, die ein Agent von Hand tippt – dieselbe Form wie LL-S159-3, die CM-S160-1 ausdrücklich nicht abdeckt.
  Behandelt: behoben in diesem Session-Commit (Hochkommas in beiden Listen zugelassen, Tests je Form, RED vorher belegt, Sperrklinke gehalten); Rückfall an CM-S160-1 vermerkt
  CM-Bezug: CM-S160-1

## Session 161 – 2026-12-07

- **LL-S161-1 – KRITISCH-Vorkommen nach Zeilen gezählt**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S161 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: ANDERE GRÖSSE
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen e18439e7 --anker KPI-kommunikation --bis 1994: geladen per Hook SessionStart:compact (e18439e7.jsonl:1098))
  Was: Die Vorlage an den User nannte zwei KRITISCH-Vorkommen in countermeasures.md, es waren sieben; der darauf gebaute Plan (Umbenennen) wurde beim Umsetzen zurückgenommen und dem User gemeldet.
  Warum: grep zählte Zeilen statt Vorkommen; lange Absätze tragen mehrere. Die Zähleinheit wurde vor dem Berichten nicht hinterfragt.
  Behandelt: Folgen behoben in 94c214d; Rückfall an CM-S127-1 vermerkt, über die Form entscheidet die Retro
  CM-Bezug: CM-S127-1

- **LL-S161-3 – Coverage-Probe änderte closed und Attribut zugleich**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S161 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen e18439e7 --anker KPI-kommunikation --bis 5649: geladen per Hook SessionStart:compact (e18439e7.jsonl:4888))
  Was: Dem User wurde berichtet, mit closed falle die Branch-Coverage von Quantity auf 99,10 %. Die Probe hatte zugleich das Coverage-Attribut entfernt; der Rückgang kam daher. Der User fragte daraufhin, ob Coverlet einen Bug habe; die Nachmessung mit je einer Änderung zeigte beide Varianten gleich.
  Warum: Die Probe änderte zwei Größen auf einmal, sodass Erfolg und Misserfolg der fraglichen Änderung nicht unterscheidbar waren.
  Behandelt: Folgen behoben: in der Folgeantwort korrigiert, ADR-S161-1 beruht auf der Nachmessung; Rückfall an CM-S116-1 vermerkt
  CM-Bezug: CM-S116-1

- **LL-S161-4 – Leerer Standardwert nur der Union angelastet**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S161 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen e18439e7 --anker KPI-kommunikation --bis 5777: geladen per Hook SessionStart:compact (e18439e7.jsonl:4888))
  Was: Die Bewertungstabelle an den User führte den leeren Standardwert als Korrektheitsnachteil der Union und OneOf als wie heute; darauf stand die Empfehlung OneOf bleibt. default(OneOf) erscheint aber still als Fall A mit default(A) – derselbe Nachteil, schwerer zu bemerken.
  Warum: Das Argument wurde nur an der neuen Option geprüft, nicht an der bestehenden. Beim Prüfen des Einwands des Users fiel es auf.
  Behandelt: Folgen behoben: Empfehlung in der Folgeantwort zurückgenommen, ADR-S161-1 begründet ohne das Argument; Rückfall an CM-S095-2 vermerkt
  CM-Bezug: CM-S095-2

- **LL-S161-5 – Form der eigenen Probe als Pflicht der selbstgebauten Union ausgegeben**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S161 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen e18439e7 --anker KPI-kommunikation --bis 5893: geladen per Hook SessionStart:compact (e18439e7.jsonl:4888))
  Was: Dem User wurde gesagt, die selbstgebaute Union brauche öffentliche Konstruktoren und ein bool HasValue, beides blocke der Hook. HasValue ist optional (Union-Doku: Teil des nicht-boxenden Musters). Der User fragte nach, wozu HasValue nötig sei.
  Warum: Was die eigene Probe enthielt, wurde ohne Abgleich mit der Doku als Anforderung des Musters wiedergegeben.
  Behandelt: Folgen behoben: in der Folgeantwort korrigiert; die Variante wurde nicht gebaut (ADR-S161-1); Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1

- **LL-S161-6 – OneOf-Reste nach dem Namen gesucht, nicht nach den Formen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S161 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-doku-referenzen (geprüft: regelquellen e18439e7 --anker KPI-doku-referenzen --bis 7578: geladen per Hook SessionStart:compact (e18439e7.jsonl:6439))
  Was: Dem User wurde gemeldet, OneOf sei überall ersetzt; tdd-process.md nannte noch .IsT0/.IsT1 als Verbot im Endpoint. Erst die Suche zum ROP-Guard vor dem Commit fand es; eine Nachsuche über oneof, .IsT, .AsT und TryPick ergab sonst nichts.
  Warum: Der Bestand wurde nach dem Namen OneOf gefiltert, nicht nach den Formen, in denen er vorkommt. Wiederholt zu LL-S158-5, dessen Verzicht auf eine Maßnahme sich auf die Seltenheit solcher Umbauten stützte.
  Behandelt: behoben in 041228d; Rückfall an CM-S095-2 vermerkt; neue offene Maßnahme CM-S161-1, Form entscheidet die Retro (User-Entscheid)
  CM-Bezug: CM-S161-1

## Session 162 – 2026-12-08

- **LL-S162-1 – Inhalt von AGENT_MEMORY aus der Start-Injektion statt aus der Datei behauptet**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S162 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: NICHT IM KONTEXT – CLS-projekt-status (geprüft: regelquellen 16790964-0d1d-44b5-be7e-c39269b51daf --anker CLS-projekt-status --bis 1099: nicht geladen seit Session-Beginn)
  Was: Im Bericht nach run-3 stand: AGENT_MEMORY.md nennt weiter run-3 als nächsten Lauf, closing-session bringe das in Ordnung. In der Datei steht der Platzhalter {{NEXT_RUN}}; run-3 war nur dessen beim Session-Start eingesetzter Wert. Folge: Die Aussage ging an den User; seine Entscheidung (Session abschließen) begründete er mit der fertigen Story, nicht mit ihr.
  Warum: Der Inhalt der Datei wurde aus der gerenderten SessionStart-Injektion abgelesen, ohne die Datei zu öffnen – derselbe Mechanismus wie LL-S116-2.
  Behandelt: Aussage im Abschluss gegenüber dem User korrigiert; Rückfall an CM-S064-1 vermerkt; begründet keine: Gewicht zu klein – der User hat den Fall als klein und selten eingestuft und eine eigene Maßnahme abgelehnt
  CM-Bezug: CM-S064-1

- **LL-S162-2 – Umstellung der aktuellen Story durch closing-session behauptet**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S162 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log 16790964-0d1d-44b5-be7e-c39269b51daf: Die nach dem Compact injizierte Agenda enthielt vor der Frage an den User den Hinweis 'US-303 → Skill gherkin-workshop, danach Aktuelle Story umstellen'; CLS-projekt-status selbst war laut regelquellen nach dem Compact nicht geladen)
  Was: Die Frage nach 'weiter' beschrieb als Option: closing-session stellt AGENT_MEMORY auf US-303 um. Die Story wird erst nach dem Gherkin-Workshop für US-303 umgestellt. Folge: keine Änderung an Dateien; die Aussage ging an den User und ist im Abschluss korrigiert.
  Warum: Das Verhalten von closing-session wurde aus der Erinnerung beschrieben, obwohl der Agenda-Hinweis im Kontext das Gegenteil sagte.
  Behandelt: Aussage korrigiert; Rückfall an CM-S064-1 vermerkt, über die Form entscheidet die Retro (bei IM KONTEXT, NICHT ANGEWENDET ist weiterer Text keine Maßnahme)
  CM-Bezug: CM-S064-1

- **LL-S162-4 – Komponententest auf sofortige Sperre aus isPending gebaut**
  Quelle: Subagent
  Stufe: GEFANGEN
  Gefunden durch: AUTOMATIK; durchgelassen von: Test-Review des Orchestrators vor der Freigabe
  Tätigkeit: PRODUKTCODE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Bericht des frontend-layer-implementer im Session-Log 16790964-0d1d-44b5-be7e-c39269b51daf: 'In der PLANUNG hatte ich vermutet, isPending erscheine sofort nach fireEvent.click'; .claude/agents/frontend-layer-implementer.md (Abschnitt Aussagen mit Beleg) verlangt, eine ungeprüfte Aussage vor dem Bauen selbst zu belegen – die Definition ist sein Systemprompt)
  Was: Die freigegebenen Komponententests von run-3 prüften toBeDisabled synchron nach fireEvent.click und blieben mit der fertigen Implementierung rot; die Sperre aus isPending erscheint erst einen Render später. Umgestellt auf waitFor mit Tor vor der Antwort, neu freigegeben.
  Warum: Die PLANUNG setzte „direkt nach dem Klick disabled" als Prüfschritt an, ohne zu belegen, dass die Sperre aus isPending synchron erscheint; das Test-Review fragte nicht nach einem Beleg. Woher die Annahme kam, nennt die Planung nicht.
  Behandelt: Vor dem Commit 155401e behoben; Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1

## Session 163 – 2026-12-08

- **LL-S163-1 – Quelle einer Drain-Begründung falsch zugeordnet: ‚RED ist kein Defekt‘ laut KPR-reichweite**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Der Gegenleser fing die Quellenangabe vor der Vorlage (Bericht gegen 08:00); doc get KPR-reichweite enthält das Wort RED nicht (geprüft S163). Prinzipien gelten als im Kontext.)
  Was: Eine Vorentscheidung im OBS-Drain begründete sich mit ‚ein roter Test in der RED-Phase ist kein Defekt‘ und nannte process.md, Abschnitt KPR-reichweite, als Quelle. Der Abschnitt sagt das nicht. Folge: keine, die Vorlage ging korrigiert an den User.
  Warum: Die Quelle wurde aus der Erinnerung zugeordnet, nicht nachgeschlagen.
  Behandelt: Vor der Vorlage korrigiert; Rückfall an CM-S064-1 vermerkt; begründet keine weitere Maßnahme (User-Entscheid): Der Gegenleser vor der Vorlage ist genau dafür da und hat gegriffen.
  CM-Bezug: CM-S064-1

- **LL-S163-2 – Sonar-Annahme von OBS-S148-4 als widerlegt gemeldet, nur die Build-Einbindung geprüft**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S163 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Antworten gegen 10:10 und 11:13 nannten die Annahme widerlegt, die Korrektur folgte gegen 11:28. Prinzipien gelten als im Kontext.)
  Was: Im Drain-Block zu Produkt-Einträgen hieß es zweimal, OBS-S148-4 (Sonar-Regeln, auf die sich Code-Kommentare berufen, im Build nicht prüfbar) beruhe auf einer widerlegten Annahme. Sonar läuft im Build, die zitierten Regeln aber nicht. Folge: Die Vorentscheidung hätte den Eintrag auf falscher Grundlage verworfen; korrigiert, bevor der User entschied, der Eintrag zog als TD-S163-1 um.
  Warum: Geprüft war, dass Sonar überhaupt im Build läuft; ob die konkret zitierten Regeln aktiv sind, wurde nicht geprüft, aber mitbehauptet.
  Behandelt: Aussage vor der Entscheidung korrigiert; Rückfall an CM-S095-2 vermerkt; neue offene Maßnahme CM-S163-1, Form entscheidet die nächste Retro (User-Entscheid)
  CM-Bezug: CM-S163-1

- **LL-S163-3 – Sichtbarkeit von Konsolenausgaben grüner Tests mit --verbose aus dem Wrapper-Code behauptet**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S163 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Die Kandidaten-Vorlage zu OBS-S144-2 stützte sich auf die Annahme; gegen 15:21 zeigte ein echter vitest-Lauf das Gegenteil, die Korrektur ging gegen 15:23 an den User. Prinzipien gelten als im Kontext.)
  Was: Die Vorlage zu OBS-S144-2 setzte voraus, dass vitest Konsolenausgaben grüner Tests mit --verbose zeigt. vitest 5 erkennt einen Agenten als Aufrufer und unterdrückt sie dann ganz. Folge: Die Lösung wurde anders umgesetzt als vorgelegt (vitest-run übergibt --silent=false), der User bekam die Korrektur mit.
  Warum: Das Verhalten wurde aus dem Code des eigenen Wrappers abgeleitet, der --verbose durchreicht – nicht aus einem Lauf von vitest.
  Behandelt: Korrektur an den User, Umsetzung angepasst; Rückfall an CM-S064-1 vermerkt; neue offene Maßnahme CM-S163-1, Form entscheidet die nächste Retro (User-Entscheid)
  CM-Bezug: CM-S163-1

- **LL-S163-4 – ToQueryString als Kandidat vorgeschlagen, obwohl die Abfrage privat ist**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S163 (an den User)
  Gefunden durch: SELBST
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Kandidat K3 mit ToQueryString in der Drain-Vorlage (Block mit der LOWER-Abfrage, ADR-S135-2), vom User gewählt; bei der Umsetzung gegen 16:37 als Abweichung gemeldet. Prinzipien gelten als im Kontext.)
  Was: Für den Test, dass die Datenbank lower() auf beiden Seiten ausführt, schlug die Vorlage vor, das SQL per ToQueryString() aus der Abfrage zu holen. Die Abfrage ist private, und CGC-internal-pflicht schließt InternalsVisibleTo aus. Folge: Der User wählte einen nicht umsetzbaren Kandidaten; umgesetzt wurde stattdessen ein Mitschnitt des tatsächlich gelaufenen SQL (dotnet-test --sql-log), mit Meldung der Abweichung.
  Warum: Die Machbarkeit des Kandidaten wurde angenommen, ohne die Sichtbarkeit der Abfrage im Code nachzusehen.
  Behandelt: Abweichung bei der Umsetzung gemeldet und anders gelöst; Rückfall an CM-S064-1 vermerkt; neue offene Maßnahme CM-S163-1, Form entscheidet die nächste Retro (User-Entscheid)
  CM-Bezug: CM-S163-1

- **LL-S163-5 – OBS-S153-2 als Produktfrage eingestuft, ohne die Projektstruktur zu prüfen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S163 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Vorlage mit Umzug in die offenen Fragen; der User verlangte gegen 17:37, sofort zu entscheiden und das Problem genauer zu erklären; erst die Erklärung prüfte die Abhängigkeitsrichtung. Prinzipien gelten als im Kontext.)
  Was: Die Vorlage wollte OBS-S153-2 (Primitive-Check in Infrastructure) als offene Produktfrage umziehen lassen. Infrastructure erreicht die Domänentypen wegen der Abhängigkeitsrichtung gar nicht, die Frage war also sofort entscheidbar. Folge: Erst die Rückfrage des Users führte zur Entscheidung; umgesetzt wurde der Ausschluss von Infrastructure aus dem Primitive-Check.
  Warum: Die Einstufung als offene Frage stützte sich auf den Eindruck, es gehe um eine Produktentscheidung; die Struktur, die die Frage beantwortet, wurde nicht angesehen.
  Behandelt: Mit dem User sofort entschieden und umgesetzt; Rückfall an CM-S064-1 vermerkt; neue offene Maßnahme CM-S163-1, Form entscheidet die nächste Retro (User-Entscheid)
  CM-Bezug: CM-S163-1

- **LL-S163-6 – Wirkung des Musters Migrations|DatabaseTypes außerhalb von Infrastructure vermutet, ohne zu suchen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S163 (an den User)
  Gefunden durch: USER
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Begründung im Umsetzungsplan gegen 18:12, Einspruch des Users gegen 18:32. Prinzipien gelten als im Kontext.)
  Was: Beim Ausschluss von Infrastructure aus dem Primitive-Check sollten die alten Einträge Migrations|DatabaseTypes bleiben, ‚weil sie auch außerhalb von Infrastructure greifen könnten‘. Solche Ordner gibt es außerhalb nicht; ein find hätte es gezeigt. Folge: Ein unnötiger Ausnahmepfad wäre stehen geblieben; der User ließ ihn entfernen, samt der veralteten Pfade in der Review-Checkliste.
  Warum: Die Möglichkeit wurde als Grund genannt, ohne am Bestand nachzusehen, ob sie besteht.
  Behandelt: Einträge und veraltete Verweise entfernt; Rückfall an CM-S064-1 vermerkt; neue offene Maßnahme CM-S163-1, Form entscheidet die nächste Retro (User-Entscheid)
  CM-Bezug: CM-S163-1

- **LL-S163-7 – Review-Vorlage stützte ‚ab Runde 2 nur den Fix-Diff‘ auf einen Fall, der dagegen sprach**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: AUSSAGE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Beide Gegenleser zur Vorlage des Review-Neuentwurfs zerlegten die Empfehlung; Bericht im Abschnitt zu K2 der überarbeiteten Vorlage. Prinzipien gelten als im Kontext.)
  Was: Der Entwurf empfahl, ab Runde 2 nur noch den Fix-Diff zu prüfen, und nannte S150 als Beleg. In S150 machte ein Fix aus Runde 1 eine Assertion wirkungslos; Runde 2 übersah das, erst Runde 3 fand es – unter dem Vorschlag hätte Runde 3 diesen Fix gar nicht mehr gesehen. Folge: keine, die Empfehlung ging nicht an den User.
  Warum: Der Fall wurde als Beleg für das Problem genommen (Runde 2 übersieht etwas), ohne zu prüfen, ob er die vorgeschlagene Lösung stützt.
  Behandelt: Empfehlung vor der Vorlage verworfen; Rückfall an CM-S064-1 vermerkt; begründet keine weitere Maßnahme (User-Entscheid): Der Gegenleser vor der Vorlage hat gegriffen.
  CM-Bezug: CM-S064-1

- **LL-S163-8 – Aussagen eines Subagenten aus der Nachklassifikation ungeprüft in eine Vorlage übernommen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: ANDERER AGENT
  Tätigkeit: PRÜFURTEIL
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-review-prozess (geprüft: Session-Log a86cb8c3-6d4b-4699-a52d-a2555bd08b9b: Der Gegenleser zur Vorlage des Review-Neuentwurfs widersprach den drei Aussagen; die Klassifikationstabelle im Scratchpad zeigt Defekte ab Runde 2 auch außerhalb der Tests. Prinzipien gelten als im Kontext.)
  Was: In die Vorlage zum Review-Neuentwurf gingen aus der Auswertung eines Subagenten ungeprüft: ‚Defekte ab Runde 2 alle in Tests‘, ‚sechs Loops am Limit‘ und ein Geschmacksanteil ‚über die Hälfte‘, obwohl die Klasse Geschmack dort noch Regelverstöße enthielt. Folge: keine, vor der Vorlage an den User korrigiert; die Zahlen kamen danach aus eigener Nachzählung.
  Warum: Die Auswertung wurde als Ergebnis übernommen statt an der Tabelle nachgeprüft, auf der sie beruhte.
  Behandelt: Vor der Vorlage korrigiert; Rückfall an CM-S047-3 vermerkt; begründet keine weitere Maßnahme (User-Entscheid): Der Gegenleser vor der Vorlage hat gegriffen.
  CM-Bezug: CM-S047-3

- **LL-S163-9 – Hilfetext von mutmut-run --frisch ohne Test geändert**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: AUTOMATIK
  Tätigkeit: PROZESSCODE
  Fehlgriff: REGEL VERFEHLT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – WRC-prozess-code (geprüft: regelquellen a86cb8c3 --bis 3469 --anker WRC-prozess-code: geladen – a86cb8c3-6d4b-4699-a52d-a2555bd08b9b.jsonl:2033 Anhang invoked_skills (ordinal-ok))
  Was: Die Hilfe zu mutmut-run --frisch wurde umformuliert, ohne dass ein Test sie hielt. Die Sperrklinke meldete zwei Überlebende (help=None, Argument ohne help). Folge: keine; der Hilfe-Test prüft jetzt beide Texte über Modulkonstanten, die Klinke hielt danach.
  Warum: Ein Hilfetext galt als Text, nicht als Verhalten, und lief deshalb am Red-Green-Schritt vorbei, obwohl write-code geladen war.
  Behandelt: Test ergänzt, Klinke gehalten; begründet keine weitere Maßnahme (User-Entscheid): Die Klinke ist genau dafür da und hat gegriffen.

## Session 164 – 2026-12-09

- **LL-S164-1 – Zurückholen in US-303 aufgenommen, ohne US-401 und den Aufschub im Archiv zu prüfen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S164 (an den User)
  Gefunden durch: SELBST; durchgelassen von: gherkin-workshop, Story-Kern (Kontext laden)
  Tätigkeit: AUSSAGE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session S164: Story-Kern K3 nannte Zurückholen 'nicht in den AK, aber der einzige Weg, einen Vertipper zu korrigieren', ohne Suche nach anderen Stories; US-401 und decisions-archive.md:67 ('Ermöglicht Undo (US-401, V1)') erst beim Umbenennen in szenario_4 per grep gefunden)
  Was: Der Workshop erweiterte US-303 um Zurückholen – das einzige Akzeptanzkriterium von US-401 (V1) – und kehrte einen bewussten Aufschub aus dem Entscheidungsarchiv um, ohne beides dem User vorzulegen; der User entschied F1 ohne diese Information. Bemerkt vor dem Commit, nachträglich vorgelegt; US-401 per User-Entscheid als OBSOLET in US-303 aufgelöst.
  Warum: Beim Ergänzen einer Operation über die Akzeptanzkriterien hinaus wurden nur die Nachbar-Stories aus 'Tiefe je Regel' betrachtet, nicht alle Stories mit derselben Operation und nicht das Archiv. Der Workshop-Skill hat keinen Schritt 'verwandte Stories'.
  Behandelt: Maßnahme CM-S164-1 (offen: Sichtung des Bestands, fachlicher Index, Workshop-Schritt); Rückfall an CM-S095-2
  CM-Bezug: CM-S164-1

- **LL-S164-2 – Einsortieren im Client vorgeschlagen, obwohl ADR-S142-1 es verwirft**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S164 (an den User)
  Gefunden durch: REVIEW; durchgelassen von: gherkin-workshop, Synthese (technische Entscheidungen TE1–TE5)
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session S164: decisions list zeigte ADR-S142-1 nur als Titelzeile ('Listen: Sortierung in der DB …'); Volltext erst nach Review-Iteration 2 per decisions get gelesen; TE3 ('Einsortieren im Client … Komponententest mit Umlaut') stand vorher in der Antwort an den User)
  Was: Als technische Entscheidung dem User vorgelegt: Ein zurückgeholter Eintrag wird im Client alphabetisch einsortiert. ADR-S142-1 legt fest, dass das Frontend nicht selbst sortiert, und verwirft Intl.Collator ausdrücklich als zweite Wahrheit. Ging in den Feature-Entwurf; Review-Iteration 2 fand es vor der Freigabe; ersetzt durch Aufteilen in Server-Reihenfolge (ADR-S164-1).
  Warum: Die Lösung folgte aus dem Muster optimistischer Updates; ob eine bestehende Entscheidung das Sortieren im Client regelt, wurde nicht nachgelesen, obwohl die ADR in der Kontextliste stand.
  Behandelt: Im Entwurf vor der Freigabe ersetzt; Rückfall an CM-S163-1 vermerkt
  CM-Bezug: CM-S163-1
