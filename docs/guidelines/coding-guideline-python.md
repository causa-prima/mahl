# Guideline für Python – der Prozess-Code unter `prozesscode/`

<!--
wann-lesen: Bevor du Python schreibst oder änderst – Werkzeuge, Hooks und Checks liegen alle unter prozesscode (nach docs/guidelines/coding-guideline-general.md)
kritische-regeln:
  - Ein Guard ist erst fertig, wenn er einmal absichtlich gebrochen und beim Anspringen gesehen wurde
  - Jede Änderung an prozesscode/ fährt die Werkzeug-Suite; rot bleiben ist keine Option
  - Werkzeuge laufen über ihre Wrapper in prozesscode, nie direkt aus .venv/bin
  - Meldungen eines Guards sagen, was zu tun ist – nicht nur, was falsch ist
-->

<a id="CGP-inhalt"></a>
## Inhalt

| Abschnitt | Inhalt | Wann lesen |
|-----------|--------|------------|
| [Geltungsbereich](#CGP-geltungsbereich) | Was dieser Code ist und was ihn von Produktcode trennt | Einmal, zum Einordnen |
| [Das Fehlerprofil](#CGP-fehlerprofil) | Warum hier andere Maßgaben gelten als für C#/TypeScript | Vor jeder Diskussion über Qualitätswerkzeuge |
| [Was gilt](#CGP-was-gilt) | Tests, Linter, Gegenprobe, Mutanten sichten, echtes Artefakt, Protokoll, unbedachte Eingaben | Bevor du etwas schreibst |
| [Was nicht gilt](#CGP-was-nicht-gilt) | Bewusst nicht übernommene Produktcode-Regeln, mit Grund | Wenn du eine Regel vermisst |
| [Werkzeuge](#CGP-werkzeuge) | venv, ruff, Wrapper | Beim ersten Aufsetzen |

---

<a id="CGP-geltungsbereich"></a>
## Geltungsbereich

Diese Guideline gilt für **Python unter `prozesscode/`** – rund 15.000 Zeilen Werkzeuge, Hooks
und Checks, abgesichert durch gut 1.000 Tests. Der Code liegt seit S129 in einem Paket und
nicht mehr unter `.claude/`; der Grund steht in `prozesscode/__init__.py` und läuft darauf
hinaus, dass ein Verzeichnis mit führendem Punkt kein Modulpfad sein kann – und Mutationstests
genau den brauchen. Dieser Code ist kein Produkt: Er hat keinen
externen Nutzer, keine User Story und kein Release. Er **steuert den Arbeitsprozess**, und
genau daraus folgen seine Maßgaben – nicht aus einer abgeschwächten Fassung der
Produktcode-Regeln.

Für C#/TypeScript gelten `coding-guideline-csharp.md` bzw. `-typescript.md` samt 100 %
Branch-Coverage und 100 % Mutation Score. Diese Zahlen gelten hier **nicht** – warum, steht
unter [Was nicht gilt](#CGP-was-nicht-gilt).

---

<a id="CGP-fehlerprofil"></a>
## Das Fehlerprofil: zwei Klassen, eine davon stumm

Der Unterschied zum Produktcode ist keine Frage der Wichtigkeit, sondern der **Art, wie Fehler
sich zeigen**. Produktcode kennt praktisch eine Fehlerklasse; Prozess-Code kennt zwei:

**Klasse LAUT** – das Werkzeug stürzt ab oder liefert Unsinn. Es fällt in derselben Minute auf
und kostet eine Korrekturschleife. Diese Klasse ist durch die Test-Suite und den automatischen
Lauf bei jeder Änderung gut gedeckt.

**Klasse STUMM** – der Guard läuft fehlerfrei durch, prüft aber nicht mehr, was er prüfen soll,
oder seine Wirkung tritt nicht ein. **Nichts schlägt fehl.** Der Ausfall zeigt sich Sessions
später als durchgerutschter Fehler und sieht dann aus wie ein Agentenfehler, nicht wie ein
Werkzeugfehler.

Drei belegte Fälle aus S128, alle in derselben Session gefunden:

- `session-agenda.py` war fehlerfrei und gut getestet – ihre Ausgabe überschritt den
  10.000-Zeichen-Cap des Runtimes, wurde durch eine Vorschau ersetzt, und die Session-Agenda
  kam **in keiner Session an**. Kein Test hätte das gefangen: Der Fehler lag an der
  Schnittstelle, nicht im Code.
- `doc.py` las eine eingerückte Beispiel-Überschrift als echte und lieferte bei
  `get KPI-doku-referenzen` **18 % des Abschnitts** – ohne Fehler, ohne Kürzungshinweis, an
  syntaktisch unauffälliger Stelle.
- `jscpd.config.json` ignorierte `Server/Migrations/**`; die Migrations liegen in
  `Infrastructure/`. Der Eintrag sah richtig aus und traf nichts.

**Die Konsequenz für jede Werkzeug-Entscheidung:** Zuerst fragen, welche Klasse eine Maßnahme
adressiert. Mehr Tests, mehr Coverage und Mutation-Testing wirken auf LAUT – die bereits
gedeckte Klasse. Gegen STUMM hilft nur, die **Wirkung** zu prüfen und Auslösungen zu zählen.

---

<a id="CGP-was-gilt"></a>
## Was gilt

**Tests sind Pflicht, und sie laufen von selbst.** Jede Änderung an `prozesscode` oder
`prozesscode/hooks` fährt die gesamte Werkzeug-Suite (PostToolUse, `checks/tooling_tests.py`).
Nach ihrem ersten Rot ruhen Suite, ruff und ESLint, bis die Änderung fertig ist – sonst meldete jeder
Zwischenstand eines Edit-Bündels erneut. Aufheben: `python3 -m prozesscode.pruefpause <merker>`
(der Hinweis nennt den Merker); spätestens am Turn-Ende prüft der Stop-Hook nach
(`checks/pruefpause.py`).
Rot bleiben ist keine Option; eine bewusste RED-Phase ist es, aber nur bis zum nächsten Schritt.
Dasselbe gilt für die **Injektionsquellen** des Session-Starts – `docs/kaizen/principles.md`
löst die Suite mit aus, weil dort der Text wächst, den ein Guard misst.

**Der Linter läuft automatisch.** `ruff` prüft jede geänderte Datei (PostToolUse,
`checks/ruff_lint.py`); der volle Lauf ist `python3 -m prozesscode.ruff-run`. Die
Regelauswahl steht mit Begründung in `ruff.toml` und ist bewusst schmal: Fehlerregeln ja, Stil
nein. **Jede `# noqa`-Suppression trägt eine Begründung im Code** – dieselbe Regel wie für
`[ExcludeFromCoverageGate]` im Produktcode.

<a id="CGP-gegenprobe"></a>
### Die Gegenprobe – ein Guard ist erst fertig, wenn er angesprungen ist

Nach dem Bauen oder Ändern eines Prüfmechanismus (Hook, Gate, Guard, Wrapper): **einmal
absichtlich brechen und bestätigen, dass er anspringt.** Ein grüner Test zeigt, dass der Aufbau
lief – nicht, dass er das Fragliche geprüft hat. Und ein Mechanismus, der nichts prüft, fällt
per Definition lautlos aus.

Praktisch: eine Wegwerfdatei anlegen, die den Fehlerfall enthält, die Meldung sehen, Datei
löschen. Das kostet zwei Minuten und ist der einzige Beleg, den es für Klasse STUMM gibt.
Die Regel steht kanonisch in
[`principles.md`](../kaizen/principles.md#KPI-kommunikation) – hier steht sie, weil sie beim
Schreiben von Guards der wichtigste Einzelschritt ist.

<a id="CGP-mutanten-sichten"></a>
### Überlebende Mutanten sichten – was geschlossen wird und was offen bleibt

Die Sperrklinke lässt keinen Mutanten neu überleben – in neuem Code ist deshalb jeder zu
beantworten; die Altlast eines Moduls schließt sie nicht, sie verhindert nur, dass sie wächst.
Geschlossen wird eine Lücke erst, wenn jemand die Überlebenden ansieht
(`mutmut-run --show <name>`). Je Mutant eine von drei Antworten:

- **Mit Folge** – er ändert ein Verdikt, einen Exit-Code, die Wahl eines Unterbefehls oder
  Pfads, einen Schreibvorgang oder einen Fehlerpfad: ein Test über den echten Aufrufpfad
  (`main()` mit argv/stdin, `conftest.cli_aufruf`), Abhängigkeiten ersetzt durch Attrappen im
  [echten Format](#CGP-echtes-artefakt).
- **Meldung oder Format** – ein Test, der die Ausgabe exakt vergleicht, tötet die Text-Mutanten
  einer Stelle meist auf einmal; oder der Text steht als Modulkonstante
  ([Meldungen](#CGP-meldungen)). argparse-Hilfetexte ebenso als Konstante, dazu ein Test, der
  sie in der `--help`-Ausgabe findet – sonst überlebt `help=None`.
- **Äquivalent** – kein Test kann ihn unterscheiden (`sys.exit(0)` → `sys.exit(None)`, ein
  Vorgabewert, der nie greift, `rsplit(".", 1)[-1]` → `[+1]`): den Code verhaltensgleich so
  vereinfachen, dass er nicht entsteht (`return` statt `sys.exit(0)`, `rpartition`,
  `read_bytes` statt `read_text(encoding=…)` für JSON), sonst als eigene Anweisung mit
  `# pragma: no mutate – <Grund>`; mehrfach im Modul gebraucht: eine kleine Hilfsfunktion
  mit dem Pragma, statt es an jede Stelle zu setzen.

Gesichtet ist ein Modul, wenn kein Mutant mit Folge mehr überlebt – das Ziel ist nicht 100 %.

**Ein Mutant wirkt auch außerhalb des Tests.** Übergibt ein Test einer Signal-Funktion
(`os.kill`, `os.killpg`) eine echte PID, macht mutmut aus `os.kill(pid, 0)` ein
`os.kill(pid, 1)` – ein echtes Signal an diesen Prozess. Deshalb nur PIDs, die ein Signal nicht
trifft oder nicht stört: `1` (init) für „lebt, gehört einem anderen" (als normaler User endet das
Signal in `PermissionError`), ein eigener Kindprozess für „lebt, gehört mir". Nie `os.getppid()`
oder die PID eines Werkzeugs, unter dem der Test läuft – unter mutmut ist das mutmut selbst, und
der Volllauf bricht mit SIGHUP ab.

<a id="CGP-echtes-artefakt"></a>
### Tests laufen gegen das echte Artefakt, nicht gegen einen Ersatz

Die häufigste Form von Klasse STUMM in diesem Code: Der Test ist grün, weil er gegen etwas
prüft, das dem Gemeinten nur ähnelt. Fünf Fälle in zwei Retro-Perioden, alle mit grüner Suite.
Drei konkrete Formen, jede mit ihrer Regel:

- **Aufrufpfad.** Ein Werkzeug, das über CLI, Hook oder Registrierung erreicht wird, bekommt
  mindestens einen Test über genau diesen Weg – `main(argv)` oder den Prozessstart, nicht nur
  die Funktion dahinter. Gibt es mehrere Varianten, prüft der Test, dass sie sich
  **unterscheiden**. (S128: 59 Tests prüften `rendere_block()`; der CLI-Parameter `--block` wurde
  nie ausgewertet, alle fünf Hooks hätten denselben Text injiziert.) Kann ein Test im
  Mutantenbaum nicht laufen, gehört er mit Grund nach `prozesscode/_mutmut_ausnahmen.py`.
- **Fremdes Werkzeug.** Wer die Ausgabe eines fremden Werkzeugs auswertet, prüft dessen
  Exit-Code und hat mindestens einen Test gegen eine **echte, gespeicherte** Ausgabe.
  Handgeschriebene Fixtures prüfen den eigenen Parser, nicht die Schnittstelle. (S129: ein
  Abbruch von `mutmut results` mitten in der Ausgabe wurde als vollständiges Ergebnis gelesen.)
  Die gespeicherte Ausgabe altert mit der Werkzeug-Version – nach einem Update wird sie
  erneuert ([Abhängigkeits-Durchsicht](../process/dev-workflow.md#DEV-abhaengigkeiten-durchsicht)).
- **Form des Bestands.** Eine Fixture hat die Form der echten Datei: mehrere Einträge, wenn
  die Datei viele hat, und den Header mit seinen Beispielzeilen, wenn sie einen trägt.
  (S131: bei genau einem Eintrag ist ein dateiweites dict vom eintragsweisen nicht zu
  unterscheiden – die Warnung gegen Datenverlust ließ den Datenverlust durch. S123/S116: der
  Header einer Tracker-Datei trägt Beispielzeilen im Eintragsformat und wurde mitgezählt.)

Prüffrage für jeden neuen Test: *Worin unterscheidet sich mein Aufbau vom Produktivfall – und
könnte der Fehler in dieser Form überhaupt auftreten?*

<a id="CGP-guard-protokoll"></a>
### Guards protokollieren ihre Auslösungen

Jeder Guard meldet beim Anschlagen seine Identität (`checks/guard_log.py`); die Dispatcher tun
das zentral, ein neuer Guard erbt es also. **Bündelt ein Guard mehrere Prüfungen** (Teilchecks
eines Dispatchers, zwei Prüfungen in einem Hook), protokolliert er jede unter eigenem Namen –
sonst verschwindet der Ausfall der einen hinter den Auslösungen der anderen. Gesichtet wird der
Bestand in der Retro (`python3 -m prozesscode.guard-stats`). Ein Guard ohne jede Auslösung ist **entweder kaputt
oder überflüssig** – von außen nicht unterscheidbar, also prüfen statt annehmen.

Zwei Regeln dazu:

- **Das Protokoll ist fail-open.** Ein Schreibfehler darf niemals einen blockierenden Guard
  mitreißen; sonst beschädigt die Messung den Mechanismus, den sie überwacht.
- **Tests schreiben nie hinein.** Eine `autouse`-Fixture in `conftest.py` lenkt das Protokoll
  um. Ohne sie zählt das Messinstrument die eigenen Tests mit – in S128 tatsächlich passiert.

<a id="CGP-meldungen"></a>
### Meldungen sagen, was zu tun ist

Ein Guard, der unverständlich scheitert, wird abgeschaltet statt repariert. Jede Meldung nennt
deshalb den **herstellenden Befehl** oder den Ausweg, nicht nur den Befund – so wie
`ruff-run.py` bei fehlendem venv die beiden Zeilen ausgibt, die es anlegen.

**Meldungstexte stehen als Modulkonstante.** mutmut mutiert nur Funktionsrümpfe; ein Text in
der Funktion erzeugt Mutanten, die nur ein wörtlicher Textvergleich töten könnte – ein Test,
der bei jeder Umformulierung bricht. Muss ein Text in der Funktion bleiben, steht er als
eigene Anweisung mit `# pragma: no mutate – <Grund>` am Ende – innerhalb von Klammern liest
mutmut das Pragma nicht, und es nimmt die erste Zeile der Anweisung ganz aus. Der Wrapper weist
solche Zeilen im Verdikt aus. Protokollschlüssel, Konstanten und Regex-Muster gehören nicht
dazu: Sie sind Verhalten und werden getestet.

<a id="CGP-unbedachte-eingaben"></a>
### Unbedachte Eingaben scheitern laut

Ein Werkzeug wird für die Eingaben gebaut, an die dabei gedacht war. Jede andere läuft oft still
durch und liefert ein falsches Ergebnis, also Klasse STUMM. Zwei Bauteile nehmen das allen
Werkzeugen ab; ein neues nutzt sie, statt sie nachzubauen:

- **Optionen:** Den Parser baut `prozesscode._cli.Parser`. Er weist abgekürzte und doppelt
  angegebene Einzelwert-Optionen ab; `tests/test_cli_konventionen.py` verbietet `ArgumentParser`
  direkt.
- **Bestand:** Ein Scan über die Dateien des Repos nimmt seine Liste aus `repo_kontext.dateien`.
  Was er nicht liest, legt `.gitignore` fest. Eine eigene Ordnerliste kennt nur die Ordner, an die
  beim Bauen gedacht war; ein neuer Cache oder fremder Code liefe dann mit.

Für alles, was keins der beiden abdeckt: beim Bauen fragen, welche Eingabe außer der gedachten
ankommen kann, und für sie einen Test schreiben.

<a id="CGP-duplikate"></a>
### Duplikate: gemessen, nicht als Gate

`jscpd` erfasst Python mit (`jscpd.config.json`), gefahren über
`python3 -m prozesscode.jscpd-run`. Duplikate werden beobachtet, nicht als Schwelle
erzwungen – ein Werkzeug, das dauerhaft rot meldet, wird nach zwei Wochen ignoriert und meldet
dann auch echte Funde wirkungslos.

Damit ein grüner Lauf trotzdem etwas aussagt, misst der Wrapper nicht die Menge, sondern den
**Zuwachs**: Die Klone, die der Bestand kennt, stehen als `BEKANNTE_KLONE` im Wrapper – jeder
mit dem Grund, warum er sich nicht auflösen lässt. Anschlagen kann nur ein neues Dateipaar oder
ein zusätzlicher Fund in einem bekannten. Löst sich ein Klon auf, sagt der grüne Lauf an, dass
die Baseline zu kürzen ist.

Der Bestand ist fast durchweg derselbe Fall: der Schlussabsatz des Hook-Docstrings, der
Import-Block und der `sys.path.insert`-Bootstrap davor. Nichts davon ist extrahierbar – der
Bootstrap muss dem ersten Import vorausgehen, und ein Docstring gehört an die Datei, die er
beschreibt. **Ein neuer Baseline-Eintrag ist die Ausnahme:** Lässt sich ein Klon extrahieren,
ist der Fund die Aufgabe.

---

<a id="CGP-was-nicht-gilt"></a>
## Was nicht gilt – und warum

Diese Regeln des Produktcodes werden **bewusst nicht** übernommen. Der Grund steht dabei, damit
niemand sie später als Versehen nachrüstet:

| Nicht übernommen | Grund |
|---|---|
| **User Stories / Gherkin-Szenarien** | Es gibt keinen externen Nutzer. Das Sollverhalten steht in `docs/process/` und den Skills; Szenarien wären eine zweite Ablage, die driftet. |
| **100 % Branch-Coverage als Gate** | Coverage misst berührte Zeilen. Klasse STUMM hat 100 % Coverage und wirkt trotzdem nicht – die Zahl beantwortet die Frage nicht, die hier zählt. Als *Metrik* ist sie zulässig, um Testlücken zu finden; als *Gate* nicht. |
| **100 % Mutation Score als Gate** | Ein Volllauf mutiert 11.606 Stellen gegen eine 1.100er-Suite: Stunden, also kein Hook. Die *Sichtung* dagegen ist wertvoll – und trifft, anders als hier bis S128 vermutet, genau Klasse STUMM: Ein überlebender Mutant in einem Guard heißt, dessen Prüfung lässt sich ändern, ohne dass ein Test es merkt. In S129 direkt gemessen, sobald der Code als Paket erreichbar war: In `check-td-capture` überlebten 10 von 105 bewerteten Mutanten, 11 weitere Stellen berührt **kein** Test – darunter die `main()` **jedes** Hooks, also die Funktion, die stdin liest und den Exit-Code setzt. Meldungstexte erzeugen keine Mutanten, wenn sie als Modulkonstante stehen ([Meldungen](#CGP-meldungen)). Werkzeug: `python3 -m prozesscode.mutmut-run --mutate <modul> [--ratchet]`. Gate ist allein die **Sperrklinke** – je geändertem Modul, vor jedem Commit ([`committing`](../../.claude/skills/committing/SKILL.md#CMT-gesamtpruefung)): Kein Mutant überlebt neu. Für neuen Code gelten damit doch 100 %, für die Altlast nicht. |
| **Stil-Linting** (Import-Sortierung, Modernisierung) | Erzeugt Diff-Rauschen an Dateien, die sonst niemand anfasst, ohne je einen Fehler zu verhindern. |

---

<a id="CGP-werkzeuge"></a>
## Werkzeuge

Alles Nötige liegt in einem venv im Repo-Root, hergestellt aus `requirements-dev.txt`.
Aufgerufen wird **immer über die Wrapper** in `prozesscode` – `.venv/bin/ruff` steht nicht
auf der Bash-Allow-Liste, und die Wrapper liefern ein Verdikt statt Rohausgabe.

Einrichtung, Befehle und der Grund für das venv (PEP 668):
[`dev-workflow.md`, Python-Werkzeuge](../process/dev-workflow.md#DEV-python-werkzeuge).
