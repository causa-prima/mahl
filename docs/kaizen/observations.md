# Observations – Beobachtungs-Backlog

<!--
Zweck: Umwege und Reibung – schon eingetreten oder absehbar – sowie Optimierungen am System.
       Falsche Ergebnisse (Defekte) gehören nach lessons_learned.md. Zählt NICHT für den Retro-Auslöser.
aufnahmebedingung: Hier steht eine Beobachtung am **Prozess** – wie gearbeitet
       wird (`prozesscode/`, `.claude/**`, `docs/process/`, `docs/kaizen/`). NICHT hierher gehört eine
       Beobachtung am **Produkt**, also am Code samt Build-/Test-Kette: die läuft über
       ADR/TD/OQ ([„Ablage: in welchen Tracker gehört dieser Eintrag?"](../../AGENTS.md#CLA-ablage)).
       Der Unterschied ist nicht kosmetisch – dieser Pool ist ratenbegrenzt, `tech-debt.md`
       nicht; ein Produkt-Thema hier belegt Drain-Kapazität, die es dort nie gebraucht hätte.
       Abgrenzung zu lessons_learned/countermeasures: [„Wann gehört etwas wohin?"](process.md#KPR-wohin).
       ABER: `obs-drain.py` parst diese Datei (via `obs_parse.py`) für den Drain-Vorschlag → das Eintrags-Format
       unten parse-stabil halten (Feld-Präfixe `- Status:` / `- Impact:` / `- Bezug:` nicht umformatieren).

Eintrag-Format:
  ## OBS-S<NNN>-<n> – Kurztitel
  - Quelle: User | Orchestrator | Subagent   (bei Agent-Quelle möglichst präzise: Subagent vs. Orchestrator)
  - Status: NEU | WIEDERVORLAGE S<bis> | WIEDERVORLAGE S<ab>–S<bis> | UMGESETZT (S<NNN>) | VERWORFEN (Grund)
            (WIEDERVORLAGE: Fenster frühestens–spätestens, Termin Pflicht; Mechanik: process.md)
  - Impact: KRITISCH | HOCH | MITTEL | GERING    Häufigkeit: gelegentlich | häufig | dauerhaft
            (Score = Impact × Häufigkeit steuert Priorität UND ob der Drain die Session
             beansprucht. Skala und Herleitung: [„Score und Behandlungswürdigkeit"](process.md#KPR-score).
             GERING zählt 0 – die Rubrik definiert es als „höchstens ein Umweg von Minuten je
             Vorfall, ohne Qualitätsfolge", nicht als „wenig".)
  - Beobachtung: <was ist nicht ideal / was fiel auf – Ist-Zustand und Schaden, ohne Ursache/Lösung>
  - Vorprägung: (optional) <was die Bewertung prägen würde: genannte Lösungen, vermutete Ursachen, Analogieschlüsse>
  - Zusammen-erledigen: <OBS-IDs, die sich in einem Zug miterledigen lassen> | keiner   (Pflicht)
            Test: Wenn ich A bearbeite – liegt B dann ohnehin offen vor mir und kostet dadurch
            deutlich weniger? Typisch bei denselben Artefakten oder derselben Sache. NICHT
            gemeint: dasselbe Problem (→ konsolidieren statt clustern), eine Vorfrage (Reihen-
            folge macht nichts billiger), bloße Themen-Ähnlichkeit. Solche Einträge bilden im
            Drain eine Einheit mit summiertem Score – so kommen kleine mit dran, wenn am Thema
            ohnehin gearbeitet wird. Offene Titel zeigt `python3 -m prozesscode.obs
            list-offen`. `keiner` ist Pflicht statt eines weggelassenen Feldes, sonst wäre
            „geprüft, es gibt keine" von „vergessen" nicht unterscheidbar; Freitext blockt
            (er fiele still auf „keine Kante" zurück). `Bezug:` ist dagegen ein freier
            Querverweis und bildet KEINE Einheit.
            **Einseitig genügt** – die Kante wird beim Lesen ungerichtet ausgewertet, eine
            gespiegelte Gegenkante wäre eine zweite Kopie derselben Information und könnte
            nur auseinanderlaufen. `obs.py get` zeigt eingehende Kanten mit an, ein Eintrag
            verrät seine Einheit also von beiden Seiten. Ziele werden beim Schreiben auf
            Existenz geprüft (Vertipper blockt), nicht mehr drainbare meldet der Drain-Satz.
  - Aufschubgrund: User | Umfang | Recherche – <warum erfasst statt sofort behoben>   (Pflicht
            für neue Einträge seit S133; trifft keiner zu, wird behoben statt erfasst. Bedeutung
            der Werte: `prozesscode/eintrag_felder.py`)
  - Entscheidung/Maßnahme: <bei Erfassung offen; beim Drain: gewählte Lösung + warum statt Alternativen / Verwerf-Grund / Aufschub-Grund + Re-Trigger>; → CM-… falls stehende Leitplanke
            (bei Erfassung mechanisch erzwungen: `prozesscode/hooks/check-obs-capture.py` lässt bei einem NEUEN Eintrag nur
             genau zwei Werte durch – `offen` oder `offen - beim Drain Kandidaten erstellen und bewerten`, nichts davor
             und nichts dahinter. Weder Kandidat noch offene Frage: beides ankert den bewusst frischen Drain-Agenten.
             Bestands-Einträge sind frei änderbar – der Drain schreibt hier seine Entscheidung hin.)

  Derselbe Hook hält bei NEUEN Einträgen zwei weitere Ausweichwege zu: die Feldliste oben ist abschließend
  (ein erfundenes `- Lösungsidee:`/`- Kandidaten:`-Feld blockt; optional sind nur `- Vorprägung:` und `- Bezug:`),
  und explizite Lösungs-Ansagen im Eintrags-Text (`Lösungsvorschlag:`, `Idee:`, `Kandidat:`, `Abhilfe:`, `Fix:` …)
  blocken ebenfalls. Ein **Risiko** zu beschreiben („X könnte passieren") ist ausdrücklich erlaubt – gemeint ist nur
  die vorweggenommene Abhilfe. Kandidaten entstehen beim Drain, nicht bei der Erfassung.

  **Wohin mit schon genannten Lösungen?** In `- Vorprägung:` (nicht tilgen, nicht in die Beobachtung mischen).
  Trennlinie: Die Beobachtung beschreibt **Ist-Zustand und Schaden** („was passiert ist, wie oft, was es kostet"),
  die Vorprägung alles, was in Richtung **Ursache, Bewertung oder Lösung** zeigt („woran es liegt", „was man tun
  sollte"). Das Feld wird erfasst, aber beim normalen `obs.py get` **nicht mitgelesen** – nur ein Hinweis erscheint,
  Abruf per `--vorprägung`. Grund: Eine Verifikationspflicht *nach* dem Lesen käme zu spät; wer den Volltext gesehen
  hat, ist geprägt. Deshalb gilt im Drain: **erst eigene Kandidaten bilden und vorlegen, dann abrufen.** Der
  Drain-Satz markiert betroffene Einträge mit `+Vorprägung`, damit das Feld nicht in Vergessenheit gerät.
  Der `obs-ok`-Marker bleibt für **echte Einzelfälle** außerhalb dieses Musters (z.B. ein umnummerierter
  Bestands-Eintrag); für genanntes Lösungswissen ist er nicht mehr der Weg – dafür gibt es das Feld.
  - Bezug: (optional) LL-S<NNN>-<n> / OBS-S<NNN>-<n> / CM-S<NNN>-<n>

  Impact = Schaden je Vorfall (process.md, Impact-Skala für Beobachtungen); Impact × Häufigkeit = Prioritäts-Matrix.
  Erfassungs-Regel: sofort & problemlos umsetzbare Einmal-Optimierung → einfach machen, kein Eintrag;
                    aufgeschoben → Eintrag.

Schnitt Defekt/Reibung, Impact-Skala, Gefahr/Kandidaten-Bewertung, Drain-Mechanismus
(Wert-/Alters-/Wiedervorlage-Lane), Wann gehört etwas wohin: docs/kaizen/process.md
-->

> **Mechanismus & Prozess:** `docs/kaizen/process.md`
> **Archiv (aufgelöste Einträge):** `docs/kaizen/archive/observations_archive.md`

---

## OBS-S158-1 – Mutationslauf bricht ab, wenn eine Testparameter-ID ä oder ß enthält
- Quelle: Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: S158, tests/test_aufrufpfad_werkzeuge.py: Eine explizite parametrize-ID mit ä/ß ('an der nächsten Maßnahme') ließ mutmut-run abbrechen – pytest endete im Mutantenbaum mit Exit 4, der Testknoten war nicht auflösbar. Nach Umbenennen der ID in ASCII lief derselbe Lauf durch. Ungeklärt ist, warum ein Parameterwert mit Ü (LÜCKE) ohne explizite ID nicht stört. Der Wrapper nennt die Ursache nicht; wer es zum ersten Mal sieht, muss den Abbruch selbst eingrenzen.
- Zusammen-erledigen: keiner
- Aufschubgrund: Recherche – Ursache ungeklärt; sie einzugrenzen braucht mehrere Mutationsläufe mit verschiedenen IDs, je Minuten
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S159-1 – Schreibende Ad-hoc-Scripte ändern Dateien an den Edit/Write-Hooks vorbei
- Quelle: Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: Auswertung der 112 Hauptsession-Logs (S159, Code-Mode-Bewertung): 174 Scratchpad-Python-Scripte wurden geschrieben, davon ändern 51 Dateien selbst (45 direkt, 6 zusätzlich mit subprocess) – Massen-Umbauten wie rename.py, phase1_umbau.py, umzug4a.py, drop_placeholders.py, fix_header.py, msg-update*.py. Erkannt per Textmuster (write_text, .write(, open(…'w'), unlink, shutil), nicht einzeln gesichtet. Dazu 80 python3-Heredocs, nicht nach Art ausgewertet. Für die Änderungen dieser Scripte laufen weder die PreToolUse-Checks aus dispatch-edit-write (u. a. check-ordinale, check-adr-capture, check-ref-direction, check-obs-capture) noch die Hinweise aus check-code-quality-nonblocking. Einzige Kontrolle ist die --allow-once-Freigabe des Script-Aufrufs, und die zeigt den Aufruf, nicht den Script-Inhalt. Ob dadurch tatsächlich Verstöße durchgingen, ist nicht ausgewertet; check-anchors wird laut committing-Skill zusätzlich vor dem Commit geprüft, die übrigen Checks nicht erhoben. Belegter Fall (S159, Sichtung Session-Log 2263a3c7): In S158 schrieb ein Python-Heredoc mit --allow-once (2026-12-01 11:51, Commit a2892ae) tests/test_lessons_entry.py großteils neu – darin eine Testzeile, die auf eine Zeilennummer verwies und die check-ordinale blockiert hätte. Der Inhalt stand im Freigabe-Prompt, aber als Teil eines 303-zeiligen Heredocs. Aufgefallen ist sie erst im Bestandsscan der Session-Agenda, wo sie als nachrangiger Einzeiler unbemerkt blieb. Damit ist belegt, dass über diesen Weg Verstöße bis in einen Commit kommen.
- Vorprägung: In der S159-Bewertung von Claude Code Code Mode (CLAUDE_CODE_EXPERIMENTAL_CODE_MODE) aufgekommen: Massen-Edits über edit() im Skript liefen durch die Edit-Hooks (PreToolUse feuert für Aufrufe aus Code unter dem üblichen Tool-Namen – Doku code-mode#permission-checks und Binary 2.1.333). Ungeprüft, ob das Modell dort edit() statt eines Python-Scripts wählt.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – Erfassung statt Sofortbehebung auf Nachfrage gewählt (S159)
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S159-2 – Mod tracker-diff blockt td set/add auf Fällig: jetzt, weil die Vorprüfung AGENT_MEMORY im alten Stand sieht
- Quelle: User + Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: python3 -m prozesscode.td set TD-S150-1 --faellig jetzt --done … wurde vom Mod tracker-diff abgewiesen: „Eine Edit-Prüfung schlägt an … TD-S150-1 steht nicht in docs/AGENT_MEMORY.md“. Das Werkzeug hätte den Punkt in AGENT_MEMORY selbst geschrieben (td.py legt ihn bei jetzt mit --done an). Ursache (geprüft: prozesscode/tracker_diff.py, edit_pruefungen): Die Vorprüfung schickt jede geschriebene Datei einzeln als Write durch die Edit-Prüfkette; check-td-capture prüft den neuen tech-debt.md-Stand gegen den alten AGENT_MEMORY-Stand. Der Docstring nennt das als hingenommenen Unterschied zum echten Edit, die Folge ist aber ein falscher Block: Der dokumentierte Weg „ein jetzt pflegt beide Dateien“ (td.py-Docstring) ist über den Mod nicht gangbar. Umweg: AGENT_MEMORY-Punkt von Hand eintragen, dann td set ohne --done. Für td add mit jetzt gilt nach demselben Mechanismus vermutlich dasselbe (ungeprüft). Für td remove eines jetzt-Postens dasselbe (geprüft S161: die Dangling-Prüfung meldete den AGENT_MEMORY-Punkt, den td remove selbst entfernt hätte). <!-- dangling-ok: Fallbeispiel --> Seit S169 fährt der Bash-Guard (check-bash-permission._tracker_schreiben) dieselbe Vorprüfung statt des abgeschalteten Mods – der falsche Block trifft jetzt dort, als deny statt im Pane. Kante zu OBS-S156-4 gelöst (anderer Mechanismus, im Drain S169 geprüft).
- Zusammen-erledigen: keiner
- Aufschubgrund: User – auf Nachfrage als OBS erfassen statt in dieser Session beheben
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S160-2 – check-belege blockt Agent-Aufträge, die fremden Text mit „(geprüft: …)“ zitieren
- Quelle: Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: Beim Pilot zu CM-S064-1 (S160) sollte ein Subagent Antworten aus alten Session-Logs bewerten; zwei Aufträge enthielten diese Antworten wörtlich, darin „(geprüft: …)“-Kennzeichen. check-belege prüfte sie als eigene Aussagen des Auftraggebers gegen den Session-Verlauf und blockte beide Aufträge (Stellen seit dem Compact nicht gelesen). Umweg: Text in eine Datei legen, der Subagent liest sie. Der Hook unterscheidet nicht zwischen eigener Kennzeichnung und zitiertem Material.
- Zusammen-erledigen: keiner
- Aufschubgrund: Recherche – erst klären, woran der Hook zitiertes Material von eigenen Aussagen trennen könnte, ohne eine Umgehung zu öffnen
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
- Bezug: CM-S064-1

## OBS-S160-3 – rueckgaben erledigt nimmt nur eine ID je Aufruf
- Quelle: Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: Nach dem Pilot mit 25 Subagenten (S160) verlangte der Rückgaben-Hook je Subagent ein python3 -m prozesscode.rueckgaben erledigt <id> --ausgang …; der Befehl nimmt genau eine ID, ein Aufruf mit mehreren brach mit einem Verwendungsfehler ab. Bei Fan-out-Läufen sind das viele gleichartige Aufrufe mit demselben Ausgang.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – Umfang: CLI-Änderung samt Tests und Sperrklinke, vom User in S160 als später bestätigt
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S166-1 – EF-Migrationsgenerator erzeugt Klassennamen mit führendem Unterstrich, Analyzer brechen den Build ab
- Quelle: Subagent
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: S166, US-303 run-1: Der Backend-Subagent erzeugte die Migration neu (Drop+Recreate-Ablauf). dotnet ef migrations add legte die Klasse _20261211091304_InitialCreate an; die Analyzer (CA1707/S101) brachen den Build ab, der Subagent benannte die Klasse von Hand um. Warum der Generator einen Namen mit führendem Unterstrich und Zeitstempel erzeugte – ob am übergebenen Namen, an der EF-Version oder am Ablauf –, ist ungeklärt; die Doku zum Drop+Recreate-Ablauf erwähnt den Fall nicht. Folge: jeder Schema-Lauf kann denselben Umweg nehmen.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken; Ursache zu klären braucht eigene Messungen (Recherche)
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S166-3 – Subagent kann auf einen Hintergrundlauf nicht warten, ohne seinen einzigen Bericht zu verbrauchen
- Quelle: Subagent
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: S166, US-303 run-1: Ein Backend-Fix-Subagent versuchte auf einen Hintergrund-qa-check mit sleep zu warten; der Bash-Guard lehnte ab, der Auftrag sagte nicht, wie gewartet wird. Ein zweiter Backend-Subagent (Datenzugriff-Umbau) gab beim Warten einen Zwischenbericht ab; der Harness nimmt je Ergebnis nur einen Bericht an, der Abschlussbericht ging nicht durch und musste per Nachricht neu angefordert werden.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken, gebündelt im OBS-Drain
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
- Bezug: OBS-S153-4

## OBS-S166-4 – Auditor-Auftrag nennt den aktuellen Stryker-Bericht nicht; Lauf-Diff sprengt die Bash-Ausgabe
- Quelle: Subagent
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: S166, US-303 run-1: Der Test-Qualitäts-Auditor der Backend-Runde vermisste im Auftrag den Pfad zum aktuellen Stryker-Bericht und musste die Überlebenden selbst suchen. Code- und Test-Qualitäts-Auditor in Runde 1: git diff des ganzen Laufs war so groß, dass Claude Code die Ausgabe in eine Datei auslagerte und nur eine Vorschau zeigte; beide mussten die Datei nachlesen.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken, gebündelt im OBS-Drain
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S166-5 – Agenten greifen zu Ad-hoc-Wegen, wo ein Werkzeug fehlt oder unbekannt ist (Archivsuche, Stryker-Auswertung, Python-Heredoc)
- Quelle: Subagent
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: S166, US-303 run-1, Rückblicke: (a) Ein Gegenleser durchsuchte docs/kaizen per grep und musste das Archiv eigens einbeziehen; ein Suchweg über Bestand und Archiv fehlte ihm. (b) Ein Gegenleser wertete den Stryker-Report mit Ad-hoc-Python aus und nannte danach stryker-summary --verbose als den besseren Weg – er kannte ihn vorher nicht. (c) Ein Frontend-Subagent versuchte ein Python-Heredoc; der Bash-Guard lehnte es als indirekte Ausführung ab. Wiederholung S168, US-303 run-4 (Quelle: Orchestrator): Um zu belegen, welcher Komponententest welchen Mutanten tötet, brauchte der Orchestrator drei Anläufe mit jq am Stryker-Report (der Bash-Guard lehnte die erste Form ab); der Funktions-Auditor der Runde 1 vermisste dasselbe Werkzeug („Survivors je Datei“). Ob stryker-summary --verbose die Zuordnung Test → Mutant zeigt, ist ungeprüft.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken, gebündelt im OBS-Drain
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S166-6 – Stryker-Timeouts nur von Hand nachzufahren; parallele Mutationsläufe erzeugen Timeouts
- Quelle: Subagent + Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: S166, US-303 run-1: qa-check weist Timeouts in geänderten Dateien aus und gibt dann kein Verdikt; ob ein Timeout ein echter Endlos-Mutant oder Last war, klärt nur ein manueller Einzellauf (dotnet-stryker --mutate <datei>). qa-check kennt kein --verbose. Gemessen: Liefen Backend- und Frontend-Mutation parallel, gab es 3 Timeouts in ShoppingListEndpoints.cs; im Einzellauf 0 (12/12 getötet). Der Backend-Subagent schlug einen automatischen Nachlauf vor. Konsolidiert aus OBS-S153-3 (S169): Am 23.11.2026 wurden zwei parallel gestartete Stryker-Läufe (Fix-Subagenten beider Schichten) wegen Speichermangel beendet; seit S156 verhindern das die Speichergruppen je Stryker (_stryker_grenzen.py). Offen bleibt hier, ob parallele Mutationsläufe das Verdikt (Timeouts) verfälschen. Randbedingungen für Kandidaten: RunLock wartet bei langen Läufen bewusst nicht (OBS-S144-4); implementing-scenario verbietet dem Subagenten --skip-stryker zur Übergabe.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken, gebündelt im OBS-Drain
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
- Bezug: OBS-S153-3

