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
