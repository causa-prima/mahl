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
  Behandelt: behoben in diesem Session-Commit: beide Sichten lesen denselben eingefrorenen Git-Stand, Gegenprobe (wechselnde Quelle grün, ohne Einfrieren rot), zwei parallele coverage-run grün; begründet keine Maßnahme: der Fix ist die Abstellung

- **LL-S160-4 – Ungeprüfte Zeitangabe in CM-S157-2 geschrieben**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Edit an countermeasures.md mit „(bis S160 eine Transkriptzeile)“, im nächsten Skript entfernt (Session-Log 953d2ef2, Punkt 6); wann der Mod auf das Band umgestellt wurde, war nicht geprüft; Prinzipien nach dem Compact eingespielt)
  Was: Beim Nachziehen der Beschreibung des Mods compact-hinweis schrieb ich, bis S160 habe er eine Transkriptzeile gezeigt. Wann er auf das Band umgestellt wurde, hatte ich nicht geprüft.
  Warum: Eine Zeitangabe wurde aus der Lage dieser Session ergänzt, nicht aus einer Quelle – Redaktionsarbeit, bei der sich der Satz nicht wie eine Behauptung anfühlte.
  Behandelt: vor dem Commit entfernt; Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1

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

- **LL-S161-2 – Grenzen von regelquellen auf dessen --help verwiesen, ohne die Hilfe aufzurufen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen e18439e7 --anker KPI-kommunikation --bis 1649: geladen per Hook SessionStart:compact (e18439e7.jsonl:1098))
  Was: process.md verwies für die Grenzen von regelquellen auf dessen --help; die Hilfe zeigte nur die erste Docstring-Zeile, die Grenzen fehlten. In der Gesamtprüfung vor dem Commit gefunden.
  Warum: Der Verweis wurde als Redaktionsarbeit geschrieben, ohne den Befehl auszuführen – genau die Tarnung, die das Prinzip benennt.
  Behandelt: behoben in 60e6986 (epilog gesetzt, per Test gesichert); Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1

- **LL-S161-3 – Coverage-Probe änderte closed und Attribut zugleich**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S161 (an den User)
  Gefunden durch: SELBST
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
  Gefunden durch: SELBST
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
  Tätigkeit: DOKU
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

- **LL-S162-3 – Doppelklick-Effekt aus jsdom als Tatsache in den Feature-Kopf geschrieben**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log 16790964-0d1d-44b5-be7e-c39269b51daf: Die Triage-Frage an den User trug noch 'wie groß die Lücke im echten Browser ist, ist ungeprüft'; der danach geschriebene Satz in features/shopping-lists.feature ließ die Kennzeichnung fallen. Prinzipien gelten als im Kontext.)
  Was: Die MVP-Notiz im Feature-Kopf lautete: Die Sperre greift erst einen Render nach dem Klick, ein schneller Doppelklick kann zwei Anfragen senden. Beobachtet war die Verzögerung nur in jsdom (Probe des Subagenten), zwei Anfragen gar nicht. Vor dem Commit abgeschwächt auf 'im Komponententest … könnte … (im Browser nicht gemessen)'.
  Warum: Beim Übertragen aus der Triage in die Doku ging die Kennzeichnung verloren – Redaktionsarbeit fühlte sich nicht wie eine Behauptung an.
  Behandelt: Vor dem Commit 155401e korrigiert; Rückfall an CM-S064-1 vermerkt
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

- **LL-S162-5 – Herkunft einer Annahme im Warum von LL-S162-4 erfunden**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log 16790964-0d1d-44b5-be7e-c39269b51daf: Der PLANUNG-Bericht des frontend-layer-implementer nennt useDeleteWithUndo nicht als Vorbild; der Vergleich steht erst in seinem späteren Bericht nach der Wegwerf-Probe)
  Was: Das Warum von LL-S162-4 behauptete, der Subagent habe das Verhalten von useDeleteWithUndo auf isPending übertragen. Die Planung nennt keine Herkunft der Annahme. Vor dem Commit durch Nachlesen im Log korrigiert.
  Warum: Ein Vergleich aus dem späteren Bericht des Subagenten wurde beim Formulieren als Ursache der früheren Annahme ausgegeben, ohne die Planung nachzulesen.
  Behandelt: Vor dem Abschluss-Commit korrigiert; Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1
