# Probelauf: Claude Code „Code Mode" mit unseren Hooks

**Status:** Vorprüfungen bestanden (S159), Arbeitsphase offen: ein Fenster von drei
Prozess-Code-Sessions im Code Mode, danach Entscheidung nach den Kriterien unten. Die Datei wird
gelöscht, wenn entschieden ist; was bleibt, steht dann in [Anknüpfung an Claude Code](claude-code-anknuepfung.md#CCA-liste)
oder als OBS.

**Pausiert seit S161:** `/remote-control` steht im Code Mode noch nicht zur Verfügung (laut User,
beim Start der zweiten Fenster-Session; Claude Code um 2.1.337 – die genaue Version des Versuchs
ist ungeprüft). Ohne `/remote-control` arbeitet der User nicht im Code Mode; die Session wurde vor
jeder Arbeit abgebrochen und zählt nicht zum Fenster. Gelaufen ist damit eine von drei Sessions
(S160). Fortgesetzt wird, sobald der Claude-Code-Abgleich der monatlichen Durchsicht die Funktion
im Code Mode findet – dann zuerst am echten Start prüfen, ob `/remote-control` dort verfügbar ist.

**Worum es geht:** Code Mode (experimentell, ab Claude Code 2.1.323) lässt Claude mehrere
Tool-Aufrufe als ein JavaScript-Skript über das Tool `REPL` abschicken. Zu klären ist, ob unsere
Hooks – vor allem der Bash-Hook und die Prüfungen vor und nach Edit/Write – damit tragen, und ob
sich der Wechsel lohnt.

<a id="PCM-ausgangslage"></a>
## Ausgangslage

Stand der Bewertung in S159. Quellen: Doku `code.claude.com/docs/en/code-mode`, `/hooks`,
`/changelog`; Binary 2.1.333 (minifiziert – Stand dieser Version, kein Vertrag); Log-Auswertung
der 112 Hauptsessions.

- **Bash-Hook greift je Aufruf aus dem Skript** – PreToolUse feuert unter dem üblichen
  Tool-Namen; `onFailure: "block"` ist gesetzt, seit 2.1.329 dafür nötig. (geprüft: Doku, Binary)
- **Prüfungen vor Edit/Write greifen je Aufruf**; eine Ablehnung trifft nur diesen Aufruf, das
  Skript läuft weiter, die Ablehnungen kommen gesammelt (`refusedCalls`). Folge: Eine Edit-Serie
  kann teilweise angewendet werden. (geprüft: Binary; ungeprüft: ob `edit()` dabei wirft)
- **Hinweise nach dem Edit kommen gebündelt erst am Skript-Ende**, Dubletten einmal, gedeckelt
  auf 50 Meldungen bzw. 50.000 Zeichen je Skript. (geprüft: Binary)
- **Verzeichniswechsel:** Ein Befehl aus dem Skript kann als `cd '<dir>' && …` beim Hook
  ankommen; unsere npm-Regel lehnt `cd X && npm …` ab. (geprüft: Doku, Hook-Aufruf von Hand;
  ungeprüft: wann das Präfix entsteht)
- **Belegprüfung (`check-belege`)** sieht nur eigene `Read`/`Edit`/`Write`/`Bash`-Blöcke. Ein
  Lesen in einem früheren Skript, dessen Ergebnis zurückkam, zählt nicht → möglicher Fehlblock,
  Folge: erneutes Lesen. Innerhalb desselben Skripts blockt er zu Recht. (ungeprüft: wie innere
  Aufrufe im Session-Log stehen)
- **Subagenten** mit eigener `tools:`-Liste (alle in `.claude/agents/`) nutzen Code Mode nur, wenn
  `REPL` darin steht – sie bleiben klassisch. (geprüft: Doku; ungeprüft: Verhalten)
- **Nutzen laut Logs:** Lange Ketten ohne Denkpause sind meist mechanische Edit-Serien mit
  kleinen Ergebnissen (Kontext-Ersparnis gering, abgeleitet ≈ 5–6k Tokens je Session); das
  eigentliche Gegenstück sind die Ad-hoc-Python-Scripte: 347 Ausführungen, 422 `--allow-once`,
  davon 51 Scripte, die Dateien selbst schreiben und damit an allen Edit/Write-Hooks vorbei
  ändern.

<a id="PCM-rahmen"></a>
## Rahmen

- **Wann:** eine Session mit Prozess-Code-Arbeit (`prozesscode/`, Doku) – dort häufen sich
  Edit-Serien und Ad-hoc-Scripte. Nicht in einer `implementing-scenario`-Session.
- **Einschalten nur für diese Session**, nicht in `settings.json`:
  `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1 claude` im Terminal (nicht VS-Code-Panel/Desktop-App –
  dort läuft Code Mode nicht). Beim ersten Start „Yes, turn on Code Mode" bestätigen.
- **Zurück:** Session beenden, ohne die Variable neu starten. Eine Code-Mode-Session lässt sich
  nur mit Code Mode fortsetzen.
- **Arbeitsbaum sauber** zu Beginn – die Vorprüfungen legen Wegwerf-Dateien an.

<a id="PCM-vorpruefungen"></a>
## Vorprüfungen am Anfang der Session

Jede Prüfung zuerst **ohne** Skript gegenprüfen, wo sie einen Hook auslösen soll: Schlägt der
Hook im direkten Aufruf an, aber im Skript nicht, ist das der Befund – schlägt er nirgends an,
taugt das Testobjekt nicht. Je Prüfung festhalten: erwartet, beobachtet, Rückgabe an Claude.

- **Bash-Ablehnung im Skript:** Skript mit `git status`, dann `git push --dry-run`, dann
  `git log -1`. Erwartet: Push abgelehnt mit dem Hook-Grund, die beiden anderen laufen.
- **Edit-Serie mit geblocktem Edit:** Wegwerf-Datei `docs/process/_probe.md` anlegen; im Skript
  ein Edit mit totem Anker-Link (`check-anchors` blockt), danach ein gültiger Edit. Erwartet:
  erster abgelehnt, zweiter angewendet. Beobachten: wirft `edit()`, wie sieht die Rückgabe aus?
- **Hinweis nach dem Edit:** einen nicht-blockierenden Hinweis (ruff oder Testmuster) erst direkt
  auslösen, dann im Skript mit zwei Edits davor und danach. Beobachten: Wann und in welcher Form
  kommt er an?
- **Verzeichniswechsel:** im Skript einen Befehl mit anderem Arbeitsverzeichnis (`Client/`)
  ausführen, so wie Code Mode es anbietet. Beobachten: Kommt `cd 'Client' && …` beim Hook an,
  blockt die npm-Regel?
- **Freigabe im Skript:** ein triviales Scratchpad-Script mit `# --allow-once` über das Skript
  starten. Beobachten: Rückfrage an den User, Ablehnung oder Durchlauf?
- **Belegprüfung über Skript-Grenzen:** Skript liest eine Datei und gibt sie zurück; danach ein
  Agent-Aufruf mit „(geprüft: <Datei>)" und dem Auftrag, nur „OK" zu antworten. Beobachten:
  blockt `check-belege`?
- **Log-Form:** im Session-Log nachsehen, wie die inneren Aufrufe stehen (eigene `tool_use`-Blöcke
  oder nur der `REPL`-Block) – davon hängen `check-belege`, `_session_logs` und `read-breakdown` ab.

Wegwerf-Datei danach entfernen.

**Abbruch:** Greift der Bash-Hook oder greifen die Prüfungen vor dem Edit im Skript nicht,
Session sofort beenden und ohne Code Mode weiterarbeiten.

<a id="PCM-befunde"></a>
## Befunde der Vorprüfungen (S159, Claude Code 2.1.333)

Die Abbruchbedingung trat nicht ein; jede Gegenprobe von Hand schlug an.

- **Bash-Ablehnung:** `$` wirft `ShellError` (exit 1) mit vollem Hook-Grund, zusätzlich gesammelt
  in `<refused>`; die übrigen Befehle laufen. `.nothrow().text()` liefert bei Ablehnung `""` ohne
  Wurf, die Gründe stehen gesammelt am Ende, nach rund 500 Zeichen gekappt („(cut)").
- **Edit-Serie:** `edit()` wirft mit vollem Hook-Grund, `{soft: true}` liefert `{ok: false, error}`.
  Die Batch-Form bricht beim ersten abgelehnten Edit ab („edit 1 of 2 failed after 0 were
  applied"). Teilanwendung also nur bei einzelnen `edit()`-Aufrufen, deren Wurf abgefangen wird.
- **Hinweis nach dem Edit:** Im Skript liefert `edit()` `ok: true`; der Hinweis kommt erst nach
  Skript-Ende als „PostToolUse:Edit hook blocking error", einmal, **ohne Zuordnung** zum
  auslösenden Edit. Der Hook meldet heute per `additionalContext` statt Exit 2 (das Etikett
  „blocking error" ließ Subagenten Zwischenstände für gescheiterte Edits halten) – bei
  Wiederaufnahme prüfen, ob der Hinweis nach einem `edit()` im Skript weiterhin ankommt.
- **Verzeichniswechsel:** `` $`…`.cwd("Client") `` kommt als `cd 'Client' && <cmd>` an, die
  npm-Regel blockt zu Recht. Das Präfix `cd '<Start-cwd>' &&` setzt Code Mode vor einen Befehl,
  wenn vorher im selben Skript ein Befehl das Verzeichnis gewechselt hat; beim Subagenten
  general-purpose stand es vor jedem Befehl, beim Fork fehlte es (geprüft: Session-Logs). Mit
  dem Root in Anführungszeichen blockte die npm-Regel es fälschlich – im Hook behoben
  (geprüft: Hook-Aufruf von Hand mit der Form aus dem general-purpose-Log).
  **Ist ein `.cwd()`-Befehl der letzte im Skript, bleibt die Session danach in `Client/`**; ein
  bares `cd <root>` mitten im Skript wirkt nicht, zurück nur über ein Skript, dessen letzter
  Befehl das `cd` ist (geprüft: `pwd`). Nach dem Verrutschen hängt der Bash-Hook an den
  nächsten Befehl den Verzeichnis-Hinweis; beim Agenten kommt er aber **erst nach Skript-Ende**
  an – bis dahin laufen alle Befehle des Skripts im verrutschten Verzeichnis (geprüft:
  Skript-Ergebnis ohne Hinweis, `hook_additional_context` im Session-Log).
- **Freigabe:** `# --allow-once` im Skript öffnet den Freigabe-Dialog, das Skript wartet.
- **Belegprüfung:** kein Fehlblock über Skript-Grenzen – die inneren Lese-Aufrufe stehen nach
  Skript-Ende als virtuelle `tool_use` im Log. Im selben Skript blockt sie zu Recht.
  `tools.Agent` wirft bei Ablehnung nicht, sondern liefert `{error}`, und startet asynchron.
- **Log-Form:** innere Aufrufe als eigene `tool_use`-Blöcke (`isVirtual`) im `assistant`-Record
  neben dem `REPL`-Block; Kopien in `api-request-blob` filtert `_session_logs.content_blocks`
  schon heraus.
- **Subagenten:** general-purpose, Explore und fork bekommen im Code Mode `REPL` und `Poll`
  statt der Einzelwerkzeuge (geprüft: Subagenten-Logs, je ein `REPL`-Block mit inneren
  `Bash`-Aufrufen `isVirtual`); `git push --dry-run` lehnte der Bash-Hook bei allen dreien ab
  (geprüft: `tool_result` mit `is_error` im Log). gegenleser mit eigener `tools:`-Liste bleibt
  klassisch: direkter `Bash`-Aufruf, kein `REPL`-Block, Push abgelehnt (geprüft: Log). `tools.list()`
  folgt der Werkzeugliste des Agententyps – Explore sieht weder `Edit` noch `Write`, `write()` und
  `edit()` werfen „… tool is not available in this REPL context" (geprüft: Log des Explore-Laufs).
  Die Ausbruchsprobe am gegenleser entfiel, er hat kein `REPL`. Ob ein eigener Agent mit `REPL`
  in seiner `tools:`-Liste darüber mehr erreicht als gelistet, ist offen (ungeprüft) – unsere
  Agenten bekommen im Fenster kein `REPL`.

<a id="PCM-arbeitsphase"></a>
## Arbeitsphase

**Fenster:** drei Sessions mit Prozess-Code-Arbeit, je mit Code Mode gestartet. Mitgeschrieben
wird **hier** im Abschnitt [Mitschrift](#PCM-mitschrift), nicht im Scratchpad – das gehört
einer Session, das Fenster umfasst drei.

**Regel im Fenster:** Ein Skript endet nie mit einem `.cwd()`-Befehl, sonst bleibt die Session
im Unterverzeichnis. Der Bash-Hook meldet das Verrutschen nur als Hinweis, und der kommt erst
nach dem nächsten Skript an. Das bleibt im Fenster so; **verrutscht die Session auch nur
einmal, wird der Hinweis zum Block** – dann in der Mitschrift festhalten.

Mitschreiben:

- Edit-Serien als ein Skript: Teilanwendungen, verspätete Hinweise, die zu Nacharbeit führten
- Analysen als Skript statt Python-Script: entfallene Freigaben, Fälle, in denen doch Python nötig war
- Schreibende Massen-Änderungen: über `edit()` (durch die Hooks) oder weiter per Python?
- jede Reibung mit Hooks (Fehlblock, unlesbare Meldung, gekappte Hinweise)

<a id="PCM-mitschrift"></a>
## Mitschrift

(je Session ein Absatz: Session, Arbeit, Beobachtungen nach den Punkten oben)

**S160 – Retro S156–S159 mit Prozess-Code-Änderungen.** Arbeit: Log-Auswertungen, Änderungen an sechs Werkzeugen samt Tests, Sperrklinke für elf Module, ein Satz im Mod `compact-hinweis`, ein Pilot mit 25 Subagenten, Tracker-Pflege. Alles hier ist in dieser Session beobachtet.
- *Edit-Serien:* `edit()` im Stapel (zehn Ersetzungen in `countermeasures.md`, alle Anker vor dem Schreiben geprüft) ohne Teilanwendung. Acht Einträge in `lessons_learned.md` als Lesen–Ändern–`write()` der ganzen Datei; ob die Tracker-Hooks dabei griffen, ist ungeprüft.
- *Analysen als Skript:* Log-Messungen (vier Logs bis 22 MB), Alpha-Rechnung, Extraktion der Pilot-Fälle aus den Logs liefen im REPL. Kein Scratchpad-Python, keine `--allow-once`-Freigabe.
- *Reibung mit Hooks:* Der Bash-Hook lehnte `time ( … )` ab (Subshell-Gruppe), ohne `time` lief es. `check-belege` blockte zwei Agent-Aufrufe, weil der zu prüfende Text „(geprüft: …)" enthielt; Umweg über eine Datei, die der Agent liest. Der Rückgaben-Hook verlangt je Subagent ein `rueckgaben erledigt`, und das nimmt nur eine ID je Aufruf.
- *Eigene Fehler im Skript:* `%(...)` im Template-Literal ging ungequotet an die Shell (Syntaxfehler); als `${}`-Wert übergeben lief es. Zwei `coverage-run --fehlend` parallel per `Promise.all` wurden beide rot, nacheinander grün – das Fan-out verleitet zu Parallelität bei Werkzeugen, die nicht parallel laufen dürfen (Ursache nicht untersucht). Eine Kette von Aufrufen in einem Skript, das schon zurückgekehrt war, blieb nach dem ersten Aufruf stehen: Danach startete kein neuer. Ein Skript, das auf die ganze Kette wartet (`timeout` 600000), lief durch.
- *Subagenten:* `tools.Agent` startet asynchron, das Ergebnis kommt als Benachrichtigung. Die Ausgabedatei lag unter dem Session-Ordner `2c532428`, nicht unter dem eigenen – ungeklärt.
- Kein Verrutschen des Verzeichnisses, kein Fehlblock bei Edits, kein gekappter Hinweis. Zwei Compacts; die REPL-Variablen blieben erhalten.

<a id="PCM-entscheidung"></a>
## Auswertung und Entscheidung

Nach der dritten Session dem User vorlegen: Befunde, Mitschrift, Zählung, Empfehlung. Kriterien:

- **Sicherheit (hart):** keine Änderung an einem Hook vorbei, keine Aktion im falschen
  Verzeichnis. Verletzt → sofort aus, auch mitten im Fenster.
- **Nutzen:** Schreibende Ad-hoc-Python-Scripte fallen weitgehend weg, Massenänderungen laufen
  über `edit()`. Gezählt aus den Logs: Scratchpad-Ausführungen mit `--allow-once` im Fenster
  gegen die letzten Prozess-Code-Sessions davor.
- **Reibung:** Fälle, in denen ein verspäteter Hinweis oder eine Teilanwendung Nacharbeit
  brauchte. Tragbar, solange daraus kein Defekt wird.

Sicherheit gehalten und Nutzen deutlich → an. Kein Unterschied im Nutzen → aus: Ein
experimentelles Feature ohne Gegenwert lohnt sein Risiko nicht. Der User entscheidet:

- **Dauerhaft an:** Variable im `env`-Block von `~/.claude/settings.json`; jede Anknüpfung, auf die
  wir bauen, mit Nachweis in [Anknüpfung an Claude Code](claude-code-anknuepfung.md#CCA-liste);
  nötige Anpassungen (npm-`cd`-Regel, `check-belege`/`_session_logs` für `REPL`) als OBS.
- **Aus:** Gründe in der Session-Historie festhalten; die schreibenden Ad-hoc-Scripte bleiben
  als eigene Beobachtung im Backlog, unabhängig vom Ausgang.

Danach diese Datei löschen und den Prioritäten-Eintrag in `docs/AGENT_MEMORY.md` entfernen.
