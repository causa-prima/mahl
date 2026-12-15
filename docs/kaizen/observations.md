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

## OBS-S151-1 – implementing-scenario: kein Weg für einen Lauf, dessen E2E-Tests sofort grün sind
- Quelle: Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: US-602 run-13 „Formular·nach dem Speichern“ (als Full-Stack geclustert, 6 Szenarien): Alle sechs neuen E2E-Tests waren sofort grün – das Formular ist eine eigene Seite und hängt beim Verlassen aus, das Backend sammelt alle Meldungen ohnehin. Der Skill verlangt im äußeren Loop einen roten E2E-Test und kennt danach nur den Ablauf mit Schicht-Subagenten, Freigabe-Anker und qa-check samt Stryker. Für „sofort grün“ gibt es keinen Pfad: Der Orchestrator musste ad hoc abweichen (Gegenprobe – Verhalten absichtlich brechen, drei der sechs Tests wurden rot; für zwei fand sich kein einfacher Bruch –, User-Bestätigung für einen Charakterisierungs-Lauf ohne Subagenten und ohne Orchestrator-Check, Review nur über den Test-Diff). Offen ist auch, warum der Workshop beim Clustering nicht erkannte, dass das Verhalten schon existiert.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – in der Abschluss-Triage von run-13 entschieden: Einzelfall; ob die Regel in implementing-scenario oder im Workshop-Clustering gehört, braucht den Blick auf weitere Läufe
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S151-3 – mutmut-Lauf stößt an die eigene Speichergrenze, Bedarf je Worker unklar
- Quelle: User + Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: Am 18.11.2026 brachte mutmut mit 20 Workern (Default os.cpu_count()) die WSL-VM in den OOM; die Distro wurde dreimal beendet. Ein Windows-Kollege hat einzelne mutmut-Prozesse mit bis zu 3,3 GB RSS gesehen (ungeprüft durch mich). Seit S151 begrenzt mutmut-run die Worker auf 4 und startet den Lauf in einer eigenen Speichergruppe (MemoryHigh=10G, MemoryMax=12G). Beim Ratchet-Lauf für check-bash-permission habe ich eine Spitze von rund 1,9 GB gemessen (geprüft: Momentaufnahmen der Gruppe). Nach dem Ratchet-Lauf für prozesscode.mutmut-run zählte app.slice aber 340.509 'high'-Ereignisse (geprüft: memory.events unter user@1000.service/app.slice). Mindestens ein Lauf ist also an MemoryHigh=10G gestoßen und wurde gedrosselt; einen OOM-Kill gab es in user.slice nicht. Welcher Lauf und welcher Test den Speicher braucht, ist offen: Fixtures, Testdaten, ein Leck oder einfach 4 x pytest über die ganze Werkzeug-Suite. Folge der Drosselung: lange Laufzeit (über 10 Minuten), und bei mehr Bedarf droht der Kill bei 12G mit einem Verdikt ohne Aussage.
- Zusammen-erledigen: keiner
- Aufschubgrund: Recherche – den Bedarf je Worker zu messen braucht mehrere volle mutmut-Läufe mit Speicherprotokoll, je über 10 Minuten
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S153-3 – Parallele Fix-Subagenten fahren gleichzeitig Stryker – beide Läufe wegen Speicherknappheit beendet
- Quelle: Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: US-803 run-4, Review-Runde 2 (2026-11-23): Ich habe einen Frontend- und einen Backend-Fix-Subagenten parallel gestartet, beide mit dem Auftrag, am Ende qa-check (samt Stryker) zu fahren. Beide Läufe wurden vom Harness wegen kritisch wenig Speicher beendet (Status killed, laut Subagenten-Berichten), ohne Hash. Seriell im Hauptthread nachgeholt liefen beide durch (Frontend 312/312, Backend 245/245). Schon in Runde 1 wurde ein Frontend-qa-check-Lauf eines Subagenten beendet, während parallel kein zweiter Stryker lief – die Ursache ist also nicht allein die Parallelität (ungeprüft). Der Skill implementing-scenario (IMP-review-loop) verbietet bei parallelen Schicht-Subagenten nur den E2E-Lauf, nicht qa-check/Stryker. Kosten: zwei verlorene Stryker-Läufe und je eine Warterunde.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – in der Abschluss-Triage von run-4 als OBS zu erfassen entschieden
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
- Bezug: OBS-S153-1

## OBS-S153-4 – Schicht-Subagenten überspringen das Warten nach der PLANUNG
- Quelle: Subagent + Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: US-803 run-4 (2026-11-23): Beide Schicht-Subagenten legten PLANUNG und RED in einen Return zusammen, statt nach der PLANUNG auf die Antwort des Orchestrators zu warten, wie die Agent-Definition (backend-layer-implementer.md, Schritt PLANUNG) verlangt. Der Frontend-Subagent übersprang sie, „weil das Spec alles festlegt“. Der Backend-Subagent begründete es zweimal damit, dass SubagentHandback den Lauf beende und die Vorgabe deshalb nicht einhaltbar sei. Das widerspricht dem belegten Ablauf: Nach dem Return setzt SendMessage den Subagenten mit vollem Kontext fort, so lief in derselben Session das Test-Review mehrfach (geprüft: Skill implementing-scenario, Hinweis „Getestet ohne Agent-Teams“, und diese Session). Hier ohne Folgen, weil keine Rückfragen offen waren; bei offenen Entscheidungen entstünde RED auf ungeklärter Grundlage. Erneut in S154 (US-201 run-1, LL-S154-2): Der Frontend-Subagent legte PLANUNG, RED-Batch und TEST-REVIEW-Signal in einen Return und entschied die offenen Punkte selbst, mit derselben Begründung (der Rückkanal beende den Lauf). Folge dort gering, das Test-Review fing den einen Fehler. Damit zwei Sessions in Folge (S153, S154).
- Zusammen-erledigen: keiner
- Aufschubgrund: User – in der Abschluss-Triage von run-4 als OBS zu erfassen entschieden
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S154-1 – Werkzeugtest test_tracker_diff.py hängt am echten Tracker und kippt mit dem Arbeitsstand
- Quelle: Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: tests/test_tracker_diff.py prüft gegen den echten docs/tech-debt.md statt gegen eine Fixture. In S154 (US-803 run-5) wurde er mitten im Lauf rot, weil neue E2E-Tests den Szenario-Anker von TD-S153-1 („Rückgängig-Toast: geteilte Umsetzung fehlt vor der zweiten Seite“) als implementiert auswiesen; erst das Entfernen von TD-S153-1 machte ihn wieder grün (geprüft: 41 grün danach). Ein Werkzeugtest, dessen Ergebnis vom inhaltlichen Arbeitsstand der Tracker abhängt, meldet Rot ohne Fehler im Werkzeug – und die Werkzeug-Suite läuft nach jedem Edit unter prozesscode/ und tests/.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – in der Abschluss-Triage von US-803 run-5 (S154) als Beobachtung entschieden
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S154-2 – Bash-Guard blockt git rm, obwohl rm erlaubt ist
- Quelle: Subagent
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: In S154 (Umbau TD-S153-1) wollte der Frontend-Subagent eine versionierte Datei per git rm -q -f Client/src/hooks/useDeleteIngredientWithUndo.ts löschen; der Bash-Guard lehnte das Glied ab. Ein einfaches rm derselben Datei ist erlaubt und erzielt für den Arbeitsbaum dasselbe. Der Agent muss die Ablehnung erst erleben, um auf rm auszuweichen; ob git rm bewusst fehlt (etwa wegen -r/-f) oder nur nicht bedacht wurde, ist ungeprüft. Erneut S166 (US-303 run-1): Der Backend-Subagent des Datenzugriff-Umbaus wollte zwei Dateien per git rm entfernen; der Bash-Guard lehnte ab, er wich auf rm plus git add aus.
- Zusammen-erledigen: OBS-S154-3
- Aufschubgrund: User – in der Abschluss-Triage von US-803 run-5 (S154) als Beobachtung entschieden
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S154-3 – Abgelehnte Bash-Kette: dass auch die erlaubten Glieder nicht liefen, fällt erst später auf
- Quelle: Subagent
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: In S154 (US-803 run-5, Review-Fix-Subagent) wollte der Subagent vor einer Gegenprobe eine Sicherungskopie anlegen: cp Client/src/hooks/useDeleteWithUndo.ts ins Scratchpad, verkettet mit sha256sum. Der Bash-Guard lehnte das Glied sha256sum ab und damit den ganzen Befehl – auch das erlaubte cp lief nicht. Das bemerkte der Subagent erst nach der Gegenprobe, als diff „No such file“ meldete; ein Vergleich gegen das Original war nicht mehr möglich (die Rücksetzung prüfte der Orchestrator von Hand). Die Ablehnungsmeldung lautet „Die Glieder davor sind erlaubt, die danach ungeprüft – einzeln aufrufen“; ob der Subagent „erlaubt“ als „ausgeführt“ gelesen hat, ist ungeprüft. Erneut S166 (US-303 run-1): Der Frontend-Subagent der vierten Fix-Runde las die Hook-Meldung ‚Die Glieder davor sind erlaubt‘ so, als seien sie gelaufen; erst später fiel auf, dass die ganze Kette nicht ausgeführt wurde.
- Zusammen-erledigen: OBS-S154-2
- Aufschubgrund: User – in der Abschluss-Triage von US-803 run-5 (S154) als Beobachtung entschieden
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S154-4 – Navigationsszenario einer neuen Seite landet in einem eigenen Lauf, getrennt von der Seite
- Quelle: User + Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: Führt eine Story eine neue Seite ein, legt der Workshop das Szenario „Von Seite X zur neuen Seite navigieren“ nach ADR-S103-1 in features/navigation.feature ab. Läufe werden je Feature-Datei nummeriert; über Dateigrenzen gibt es nur braucht:-Kanten (wartet auf), kein „wird zusammen umgesetzt“ (scenario-clustering.md, Run-Tag). implementing-scenario setzt einen Lauf pro Durchgang um. Folge: Seite und Weg dorthin entstehen in zwei Durchgängen, obwohl sie inhaltlich zusammengehören; dazwischen ist die Seite nur per Adresse erreichbar, und das Review meldet erwartbar den fehlenden Navigationseintrag (UX-Guideline: jede Route hat einen Eintrag). Aufgefallen bei US-201 run-1 (Einkaufsliste, Leerzustand) und CROSS-navigation run-6; der User hat beide in einem Durchgang umsetzen lassen.
- Vorprägung: Im Gespräch erwogen: V1 – Regel in implementing-scenario (Architektur-Check, ATDD-Gate): offenen @CROSS-navigation-Lauf mit braucht: auf genau den Lauf, der die Seite einführt, im selben Durchgang mitnehmen, ohne Werkzeugänderung. V2 – neuer Kantentyp „· mit:<ref>“ (zusammen umsetzen), den next_run.py versteht (Parser, --check, Tests). V3 – Szenario in die Story-Datei: widerspricht ADR-S103-1. Der User wollte V2 als OBS gemerkt haben.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – der User hat entschieden, die Workshop-/Werkzeugänderung jetzt nicht umzusetzen und V2 als OBS zu merken
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S154-5 – Kopf-Regel mit Test-Vermerk: kein Abgleich, ob der Test entstanden ist
- Quelle: User + Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: Seit dem Vermerk '→ <Absicherung> · run-N' an Kopf-Regeln ohne Szenario (scenario-clustering.md, CLU-kopf-regeln) gibt check-atdd-gate die Regeln eines Laufs aus. Ob nach dem Lauf zu jeder so vermerkten Regel wirklich ein Test existiert, prüft nichts: Die Ausgabe erleichtert es, garantiert es aber nicht. Bisher entstanden solche Tests ad hoc (z.B. das Ladeverhalten der Rezeptseiten erst in einem Lauf einer anderen Story), und ohne Abgleich bleibt eine vergessene Regel unbemerkt. Ein Abgleich bräuchte eine maschinenlesbare Verbindung Test ↔ Regel; heute nennen die Testkommentare die Regel nur als Freitext (ADR-S106-3, Kategorie 'Vertrag aus dem Feature-Kopf'). Dazu kommt der Fall davor: Ein Vermerk mit Formfehler ('->' statt '→', 'run2'), ein Vermerk ohne Lauf (nach dem Workshop, vor dem Clustering) und ein Vermerk auf einen Lauf ohne Szenario erscheinen in der Gate-Ausgabe nicht, und nichts meldet sie – anders als bei den Lauf-Kommentaren der Szenarien (find_malformed_run_comments, next_run --check). Die Grenze steht in CLU-kopf-regeln; dort ist nur ein manueller Abgleich nach dem Clustering vorgesehen.
- Vorprägung: Im Gespräch genannt: mechanischer Abgleich nach dem Muster von td_due beim Abschluss eines Laufs.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – zuerst Workshop-Vermerk und Gate-Ausgabe; der Abgleich ist der teuerste Teil und lohnt erst, wenn vermerkte Regeln trotzdem ohne Test bleiben.
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S154-6 – qa-check Frontend: ESLint meldete einmal prefer-immutable-types an unverändertem Code, nicht reproduzierbar
- Quelle: Subagent + Orchestrator
- Status: UMGESETZT (S167)
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: US-201 run-2, Review-Fix-Subagent (2026-11-25 18:44): qa-check --layer frontend brach vor Stryker mit drei ESLint-Fehlern ab, alle functional/prefer-immutable-types („ReadonlyDeep gefordert, tatsächlich ReadonlyShallow“) an Parametern vom Typ RecipeFormValues (Client/src/domain/recipe.ts:24 und :86, Client/src/hooks/useRecipeCreation.ts:17). Keine dieser Zeilen und keine der beiden Typ-Definitionen stand im Diff. Fünf Minuten später waren eslint-run und qa-check --skip-stryker grün, ohne Änderung an diesen Stellen; der Subagent hatte nur PlannedRecipesPage.tsx geändert. Nachgeprüft und ausgeschlossen (geprüft in S154): ESLint-Cache (eslint läuft ohne --cache); Parallelität innerhalb von qa-check (tsc -b und ESLint laufen nacheinander, die umgekehrte Reihenfolge in der Ausgabe ist stdout-Pufferung); ein Eingriff des 3 s vorher gestarteten Backend-qa-check (schreibt nichts unter Client/); die Reihenfolge tsc -b → ESLint (tsc schreibt wegen noEmit nur .tsbuildinfo; npm run typecheck mit anschließendem eslint-run grün); dreimal eslint-run hintereinander grün. Auffällig, aber nicht als Ursache belegt: Der Subagent schickte Edit und qa-check im selben Zug ab, das Edit-Ergebnis kam 3 s nach dem qa-check-Start. Folge: ein verlorener qa-check-Lauf und eine Rückfrage des Subagenten. Erneut S166 (US-303 run-1): qa-check Frontend brach beim Subagenten der dritten Fix-Runde mit drei prefer-immutable-types-Fehlern in unveränderten Dateien ab (domain/recipe.ts, hooks/useRecipeCreation.ts); im nächsten Lauf waren sie weg. Zweites Auftreten, Ursache weiter ungeklärt. Erneut S167 (US-303 run-2, Haupt-Thread): recipesApi.ts:29, im nächsten Lauf weg. Ursache belegt: prozessweiter Cache von is-immutable-type mit einem gemeinsamen Schlüssel für alle readonly-Arrays, dazu Prüfreihenfolge von ESLint nach Lese-Ende (10/10 Zufallsreihenfolgen mit Fehlalarm, 0/5 ohne Cache).
- Zusammen-erledigen: keiner
- Aufschubgrund: Recherche – die Ursache blieb nach fünf Prüfungen offen; ohne zweiten Fall gibt es nichts mehr zu vergleichen
- Entscheidung/Maßnahme: Globalen Cache in Client/eslint.config.js abgeschaltet (NODE_ENV=test, wirkt für alle Aufrufwege; Gegenprobe 6/6 → 0/6). Verworfen: lokaler Patch der Bibliothek (User). Restproblem – Verstöße in Typen mit mehreren readonly-Arrays können übersehen werden – als TD-S167-1 erfasst; Guideline-Falle in coding-guideline-typescript.md auf die belegte Ursache umgeschrieben.

## OBS-S155-3 – Wirkung eines Modellwechsels auf Regeln und Workflows bleibt unbeobachtet
- Quelle: User
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: Skills, Regeln, Guidelines, Agenten-Aufträge und die Bewertungen in Retro und Drain sind auf das Verhalten des Modells abgestimmt, mit dem sie entstanden. Das Modell wechselt: In den Session-Logs steht bis 2026-09-10 claude-opus-5, ab 2026-09-24 claude-opus-5-5 (geprüft: Modell-Feld je Nachricht in den Logs). Mit einem Wechsel kann sich ändern, welche Regeln überhaupt nötig sind (manche befolgt ein neueres Modell ohnehin), welche Fehler neu auftreten und wie Einstufungen ausfallen. Heute hält kein Eintrag fest, mit welchem Modell ein Ergebnis entstand, und ein Wechsel ist nirgends Anlass, etwas zu prüfen. Damit ist nicht unterscheidbar, ob eine Verschiebung – bei Einstufungen, Fehlerhäufigkeit oder der Wirkung einer Regel – am Prozess liegt oder am Modell. Für die Einstufung der Retro regelt das neue Kaizen-Konzept die Messung; alle übrigen Workflows sind offen. Ergänzung S163: Bei der Nachklassifikation der Review-Loops S143–S154 (sieben Loops, nur Runde 2 bis 4) waren 74 von 102 Funden des Code-Quality-Auditors (ohne Dubletten, 73 %) Geschmack; beim Test-Quality-Auditor 35 von 83 (geprüft: Klassifikationstabelle der Session S163). Alle Auditoren und Implementierer laufen auf sonnet, nur der gegenleser auf opus (geprüft: model-Feld in .claude/agents/*.md, S163). Ob der hohe Geschmacksanteil am Modell, am Auftrag oder an der Rolle liegt, ist ohne Modellangabe je Ergebnis nicht unterscheidbar – das ist ein konkreter Fall dieser Beobachtung. Eine Erprobung von opus für Test-Quality-Auditor und Design-Review war beim Review-Neuentwurf als Option genannt; der User hat sie davon getrennt (S163) – sie gehört hierher.
- Vorprägung: Der User nannte blinde Mehrfachbewertungen auch als Vergleich zwischen Modellversionen. Hängt eng mit der Neubewertung des Regelbestands zusammen, die ebenfalls vom Modell abhängt.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – der User sieht den Punkt über die Retro hinaus als Beobachtung vor (S155); für die Einstufung in der Retro ist er im Konzept geregelt
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
- Bezug: OBS-S155-2

## OBS-S156-2 – Maßnahmen-Einträge in countermeasures.md wachsen zu Changelogs
- Quelle: Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: dauerhaft
- Beobachtung: countermeasures.md hat rund 150 KB (geprüft: wc -c, Retro S156). Einzelne AKTIV-Einträge tragen jeden Rückfall seit ihrer Entstehung als eigenen Nachtrag mit Begründung, CM-S064-1 etwa über 7.000 Zeichen. Wer einen Eintrag per cm get liest, um über die nächste Reaktion zu entscheiden, liest die ganze Geschichte mit; der aktuelle Stand (Form, Kriterium, letzte Reaktion) ist darin schwer zu finden. Die Datei wird nicht injiziert, die Kosten fallen also je Abruf an, nicht je Session. Teil-Nachsorge S156 (Vorschlag des Users): Die Gesamtprüfung im Skill committing (Punkt „Knapp genug?“) verlangt jetzt, dass ein Nachtrag an einen Tracker-Eintrag diesen auf den aktuellen Stand bringt statt Geschichte anzuhängen. Das ist eine nachgelagerte Prüfung je Commit; die Ursache (Eintragsform, die zum Anhängen einlädt) bleibt offen.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – gehört in die Überführung der Kaizen-Neuordnung, nicht in die Retro (Retro S156, vom User nicht widersprochen)
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S156-3 – mutmut zählt Mutanten an Default-Argumenten als überlebt, obwohl ein Test sie tötet
- Quelle: User + Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: S156, prozesscode.stryker-summary, find_latest_report(base_dir="StrykerOutput/Backend"): Die drei Mutanten am Default-Wert des Parameters überleben laut mutmut in drei Läufen. Der Test test_ohne_pfad_liest_die_auswertung_dort_wo_dotnet_stryker_ablegt ruft die Funktion ohne Argument auf und wird rot, wenn derselbe Mutant von Hand in die Quelle gesetzt wird (geprüft: pytest, 1 failed). Vermutete Ursache (ungeprüft, mutmuts Quelltext nicht gelesen): Die öffentliche Funktion im Mutantenbaum trägt die Original-Signatur mit dem Original-Default (geprüft: mutants/prozesscode/stryker-summary.py, Kopf von find_latest_report) und reicht das Argument gebunden an den Mutanten weiter, dessen eigener Default dann nie greift. Folge, wenn das stimmt: Jeder Default-Argument-Mutant ist ein Schein-Survivor; er drückt den Score und schickt beim Sichten in eine Lücke, die es nicht gibt.
- Zusammen-erledigen: keiner
- Aufschubgrund: Recherche – die Ursache liegt in mutmuts Trampolin und braucht das Lesen seines Quelltexts
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S156-4 – Mod tracker-diff liest verkettete Tracker-Befehle als einen und weist sie ab
- Quelle: Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: S156: Der Befehl 'python3 -m prozesscode.obs set OBS-S156-2 --beobachtung-anhängen "…" && python3 -m prozesscode.obs add … --beobachtung "…"' wurde von der Mod tracker-diff abgewiesen ('argument --beobachtung: not allowed with argument --beobachtung-anhängen'), obwohl beide Aufrufe einzeln gültig sind und danach einzeln durchliefen. Ursache (geprüft: prozesscode/tracker_preview.py, Funktion mit shlex.split(command)): Die Vorschau zerlegt den ganzen Befehl per shlex, der Verkettungsoperator wird zum gewöhnlichen Wort, und die Argumente beider Aufrufe landen im Parser des ersten. Folge: ein Umweg (einzeln aufrufen), kein falsches Ergebnis. Rückfall S159: Auch „td set … ; python3 -m prozesscode.session-agenda --ueberblick“ wurde abgewiesen („unrecognized arguments: python3 -m prozesscode.session-agenda --ueberblick“) – der Operator ; verhält sich wie &&. Dazu eine zweite Form: ein einzelner td set über mehrere Zeilen mit \ am Zeilenende wurde abgewiesen („unrecognized arguments:“ ohne sichtbares Argument), einzeilig lief derselbe Aufruf durch. Vermutlich dieselbe Zerlegung per shlex über den ganzen Befehl (ungeprüft).
- Zusammen-erledigen: keiner
- Aufschubgrund: User – Umfang: die Behebung berührt den Prüfweg der Vorschau und braucht Tests und Sperrklinke (User, S156)
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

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
- Beobachtung: python3 -m prozesscode.td set TD-S150-1 --faellig jetzt --done … wurde vom Mod tracker-diff abgewiesen: „Eine Edit-Prüfung schlägt an … TD-S150-1 steht nicht in docs/AGENT_MEMORY.md“. Das Werkzeug hätte den Punkt in AGENT_MEMORY selbst geschrieben (td.py legt ihn bei jetzt mit --done an). Ursache (geprüft: prozesscode/tracker_diff.py, edit_pruefungen): Die Vorprüfung schickt jede geschriebene Datei einzeln als Write durch die Edit-Prüfkette; check-td-capture prüft den neuen tech-debt.md-Stand gegen den alten AGENT_MEMORY-Stand. Der Docstring nennt das als hingenommenen Unterschied zum echten Edit, die Folge ist aber ein falscher Block: Der dokumentierte Weg „ein jetzt pflegt beide Dateien“ (td.py-Docstring) ist über den Mod nicht gangbar. Umweg: AGENT_MEMORY-Punkt von Hand eintragen, dann td set ohne --done. Für td add mit jetzt gilt nach demselben Mechanismus vermutlich dasselbe (ungeprüft). Für td remove eines jetzt-Postens dasselbe (geprüft S161: die Dangling-Prüfung meldete den AGENT_MEMORY-Punkt, den td remove selbst entfernt hätte). <!-- dangling-ok: Fallbeispiel -->
- Zusammen-erledigen: OBS-S156-4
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

## OBS-S164-1 – Session-Start meldet ungeclusterte Szenarien auch für noch nicht erreichte Phasen
- Quelle: User + Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: dauerhaft
- Beobachtung: Der Nachrang-Stub 'Ungeclusterte Szenarien: N offen, ohne # @run-N – je ein Einzel-Lauf' (session-agenda.py, modul_ungeclusterte_szenarien) zählt alle offenen Szenarien ohne Run-Tag, unabhängig von ihrer Phase. In S164 meldete er 8 – alle aus features/interaction.feature (Phase V1) und features/resilience.feature (Phase MVP), bei Projektphase SKELETON. Der Hinweis las sich als anstehende Arbeit; der User fragte, ob sie jetzt dran seien, und die Klärung kostete eine Recherche-Runde. Idee des Users: zusätzlich auf die erreichte Phase filtern, dann entfallen sie bis dahin.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – Umfang: Änderung an session-agenda.py mit TDD und Mutations-Sperrklinke, nicht am Session-Ende
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S166-1 – EF-Migrationsgenerator erzeugt Klassennamen mit führendem Unterstrich, Analyzer brechen den Build ab
- Quelle: Subagent
- Status: NEU
- Impact: MITTEL    Häufigkeit: gelegentlich
- Beobachtung: S166, US-303 run-1: Der Backend-Subagent erzeugte die Migration neu (Drop+Recreate-Ablauf). dotnet ef migrations add legte die Klasse _20261211091304_InitialCreate an; die Analyzer (CA1707/S101) brachen den Build ab, der Subagent benannte die Klasse von Hand um. Warum der Generator einen Namen mit führendem Unterstrich und Zeitstempel erzeugte – ob am übergebenen Namen, an der EF-Version oder am Ablauf –, ist ungeklärt; die Doku zum Drop+Recreate-Ablauf erwähnt den Fall nicht. Folge: jeder Schema-Lauf kann denselben Umweg nehmen.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken; Ursache zu klären braucht eigene Messungen (Recherche)
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

## OBS-S166-2 – Prüfpause meldet Zwischenstände eines Mehrfach-Edits als blocking error und hält ESLint bis qa-check zurück
- Quelle: Subagent
- Status: NEU
- Impact: MITTEL    Häufigkeit: häufig
- Beobachtung: S166, US-303 run-1: Zwei Frontend-Subagenten (Fix-Runden 1 und 2) berichteten, dass der PostToolUse-Hook der Prüfpause nach einem einzelnen Edit mitten in einer zusammengehörigen Änderung (mehrere Edits an einer Datei) einen Fehler als ‚blocking error‘ meldet, obwohl der Zwischenstand erwartbar unfertig ist. Danach hält er ESLint-Meldungen zurück, sodass sie erst im qa-check-Lauf auftauchen. Beide Subagenten werteten die Meldung zunächst als echten Fehler und verloren Zeit.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken, gebündelt im OBS-Drain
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
- Beobachtung: S166, US-303 run-1: qa-check weist Timeouts in geänderten Dateien aus und gibt dann kein Verdikt; ob ein Timeout ein echter Endlos-Mutant oder Last war, klärt nur ein manueller Einzellauf (dotnet-stryker --mutate <datei>). qa-check kennt kein --verbose. Gemessen: Liefen Backend- und Frontend-Mutation parallel, gab es 3 Timeouts in ShoppingListEndpoints.cs; im Einzellauf 0 (12/12 getötet). Der Backend-Subagent schlug einen automatischen Nachlauf vor.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S166-Triage: als Beobachtung vermerken, gebündelt im OBS-Drain
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
- Bezug: OBS-S153-3

## OBS-S168-1 – ADR-Volltexte per Pflicht-Lesedatei statt im Prompt jedes Prüfers – als Regelweg in review-code prüfen
- Quelle: Orchestrator
- Status: NEU
- Impact: MITTEL    Häufigkeit: dauerhaft
- Beobachtung: S168, US-303 run-4, beide Review-Runden: review-code verlangt, die vom Orchestrator gewählten ADRs im Prompt jedes Auditors auszuschreiben (RVC-agenten-spawnen). Bei fünf Auditoren je Runde und sechs ADRs sind das rund 100 KB Prompt-Ausgabe je Runde, jedes Mal dieselben Texte. Stattdessen lagen die Volltexte in einer Auftragsdatei im Scratchpad, die jeder Auditor als Erstes ganz lesen und das im Bericht bestätigen musste; alle zehn Auditoren bestätigten es, False Positives aus fehlender ADR-Kenntnis traten nicht auf. Offen ist, ob das als Regelweg taugt: Die Regel begründet die Mitgabe mit einem realen Vorfall (ADR-S106-3 fehlte im Prompt, zwölf Fehlalarme) – ob eine Lesepflicht ihn ebenso sicher verhindert, ist mit einer Session nicht belegt, und der Skill nennt die Mitgabe ausdrücklich nicht optional.
- Zusammen-erledigen: keiner
- Aufschubgrund: User – S168-Triage: als Beobachtung vermerken; ändert eine Querschnittsregel in review-code, vorher Gegenleser
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
