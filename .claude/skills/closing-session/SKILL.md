---
name: closing-session
description: >
  Session ordentlich abschließen: Doku-Änderungen, lessons_learned, AGENT_MEMORY aktualisieren
  und die Session-Historie als Abschluss-Commit schreiben. Verwende diesen Skill wenn die
  aktuelle Arbeits-Session beendet werden soll.
user-invocable: true
---

# Session abschließen

1. <a id="CLS-reflektieren"></a>Session intern reflektieren – **kein Output an User, kein Warten**:
   - Was war schwierig / hat nicht funktioniert – und warum?
   - **Welche falschen Ergebnisse entstanden** – falsche Aussage, fehlerhafter Code oder Test,
     widersprüchlicher Text? Erfasst wird, was die eigene Arbeit verlassen hat oder eine Prüfung
     außerhalb der eigenen Schleife fand ([Erfassungsgrenze](../../../docs/kaizen/process.md#KPR-erfassungsgrenze));
     selbst vor der Weitergabe Bemerktes nicht – trifft es eine Maßnahme, nur der Rückfall-Vermerk.
     Für jeden selbst bemerkten Fehler trotzdem fragen: **Wäre er mit vertretbarem Aufwand
     mechanisch zu verhindern gewesen?** Wenn ja, eine Abweichung
     ([Rückblick am Arbeitsende](../../../docs/kaizen/process.md#KPR-arbeitsende); die Rückblicke
     der Subagenten dieser Session gehören dazu). Steht für einen davon die
     Maßnahme noch aus, die laut [Reaktions-Tabelle](../../../docs/kaizen/process.md#KPR-reaktion)
     bis Session-Ende stehen muss, wird sie jetzt umgesetzt oder als offene Maßnahme mit Termin
     angelegt (User informieren) – nicht auf die Retro verschoben.
   - Trat eine Situation ein, die eine bestehende Maßnahme verhindern soll – auch ohne Schaden? Dann
     ist das ein Rückfall und wird an der Maßnahme vermerkt.
   - **Umwege und Reibung fürs Backlog (`docs/kaizen/observations.md`)?** – Agenten tragen
     proaktiv bei: eingetretene oder absehbare Verschwendung, wie das System besser wäre. Leitfrage:
     **Welcher Teil der Arbeit wäre auf anderem Weg effizienter gewesen?**
   Diese Punkte werden beim [Umsetzen der Doku-Änderungen](#CLS-doku-umsetzen) (Beobachtungen → `observations.md`, per `obs.py add`)
   und beim [Erfassen der Defekte](#CLS-lessons) (→ `lessons_learned.md`) dokumentiert.

2. <a id="CLS-doku-bedarf"></a>Dokumentations-Änderungsbedarf prüfen + Beobachtungs-Prompt – **einziger Schritt mit User-Interaktion**:
   Prüfen: Muss irgendein Dokument angepasst werden? (AGENT_MEMORY, GLOSSARY, CODING_GUIDELINEs, etc.)
   - Falls in dieser Session eine neue Guideline eingeführt oder wesentlich erweitert wurde: prüfen
     welche Skills sie referenzieren sollen, und ob bestehende Feature-Files einen Retrofit-Workshop brauchen.

   **Leichter Beobachtungs-Prompt (immer stellen, kombiniert mit obigem):** Den User aktiv fragen:
   > „Ist dir diese Session etwas aufgefallen – ein **falsches Ergebnis** (→ `lessons_learned.md`)
   > oder ein **Umweg, eine Reibung, eine Idee** (→ `observations.md`)? Beides möglich."

   Erfasstes nach der Art des Schadens ablegen ([Schnitt](../../../docs/kaizen/process.md#KPR-schnitt)):
   falsches Ergebnis → [`lessons_learned.md`](#CLS-lessons); Umweg, Reibung, Abweichung ohne Schaden,
   die das System zuließ → `observations.md` (Format §`observations.md`, Status NEU, `Quelle: User`).
   Defekt mit Umweg daneben → beide, per `Bezug:` verlinkt.
   - **Beim Erfassen Ziel/Problem korrekt benennen** (nicht eine vermutete Lösung): die zum Verständnis nötigen Details sind *jetzt* präsent, beim späteren Drain oft nicht mehr ableitbar. Bei echter Unklarheit kurz rückfragen statt zu raten – eine falsch erfasste Beobachtung verleitet den Drain zu plausiblen, aber falschen Kandidaten.
   - **Lief unmittelbar zuvor die [Offene-Punkte-Triage aus `implementing-scenario`](../implementing-scenario/SKILL.md#IMP-abschluss)** (Szenario → direkter Abschluss): Die offenen Punkte wurden dort schon mit dem User surfacet + triagiert. Dann die als „vermerken" entschiedenen LL/OBS **hier** schreiben (gebündelt) und den obigen Prompt nur **ergänzend** stellen (was die Triage nicht abdeckte) – nicht dieselbe Frage voll wiederholen.

   - Falls Doku-Vorschläge oder Beobachtungen vorliegen: konkret formulieren und dem User **JETZT** präsentieren. **Warten auf Antwort.**
     **Jede vorgeschlagene Beobachtung nennt ihren Aufschubgrund** (Wert und konkreter Grund, wie ihn
     `obs add --aufschubgrund` verlangt) – nicht erst beim Erfassen. Ohne Aufschubgrund ist es keine
     Beobachtung, sondern eine Behebung: dann jetzt beheben und das so vorschlagen. Zerfällt ein Punkt
     in einen behebbaren und einen aufzuschiebenden Teil, den behebbaren jetzt erledigen und nur den
     Rest erfassen. **Spricht nur der Umfang gegen das Beheben, das so sagen** – ob er einen
     Aufschub trägt, bewertet der User; sein „später" wird `User – Umfang: …`.
   - Falls nichts anzupassen / keine Beobachtung: direkt mit dem [Erfassen der Defekte](#CLS-lessons) weitermachen.

3. <a id="CLS-doku-umsetzen"></a>Dokumentations-Änderungen umsetzen (falls User zugestimmt hat):
   - Dokumente anpassen, dann weiter mit dem [Erfassen der Defekte](#CLS-lessons).
   - **Neue Beobachtungen** (aus dem Beobachtungs-Prompt) → **per Script erfassen**, nicht per Edit:
     ```
     python3 -m prozesscode.obs list-offen        # erst die offenen Titel ansehen – für --zusammen-erledigen
     python3 -m prozesscode.obs add --titel "…" --quelle <User|Orchestrator> --impact MITTEL \
         --haeufigkeit dauerhaft --beobachtung "…" \
         --zusammen-erledigen keiner --aufschubgrund "<Wert> – <konkreter Grund>"
     ```
     `--aufschubgrund` ist Pflicht: warum erfasst statt sofort behoben (erlaubte Werte: `obs add --help`).
     Trifft keiner zu, wird nicht erfasst, sondern jetzt behoben.
     Das vergibt die ID, hängt den Eintrag an und setzt das Entscheidungsfeld auf den einzigen bei
     der Erfassung zulässigen Wert – ein Eintrag kann so nicht in der Form entstehen, die
     `check-obs-capture.py` blocken müsste. Nebeneffekt: Die Datei muss dafür nicht gelesen werden.
     **`--zusammen-erledigen` ist Pflicht** und verlangt eine echte Prüfung: Nennt einen offenen
     Eintrag nur, wenn er sich **in einem Zug miterledigen** ließe: Bearbeite ich den neuen,
     liegt jener dann ohnehin offen vor mir und kostet deutlich weniger? Typisch bei denselben
     Artefakten. Nicht bei bloß ähnlichem Thema, nicht bei einer Vorfrage. Sonst `keiner`.
     **Impact/Häufigkeit ehrlich wählen** – sie entscheiden nicht nur die Reihenfolge, sondern ob
     der Drain überhaupt eine Session beansprucht. `GERING` zählt 0 (höchstens ein Umweg von Minuten je Vorfall, keine Qualitätsfolge)
     und wird nie einzeln behandelt: Hochstufen aus Höflichkeit kauft dem Projekt eine Session ab,
     Abstufen aus Bequemlichkeit versenkt den Eintrag.
     KEINE Lösung jetzt umsetzen, wenn sie aufgeschoben/nicht-trivial ist – der Drain evaluiert
     (Evaluierungs-Gate).

4. <a id="CLS-lessons"></a>`docs/kaizen/lessons_learned.md` – Defekte erfassen. Nur falsche
   Ergebnisse; Umwege und Reibung gehen nach `observations.md`. Keine Defekte → kein Eintrag, auch
   keine Überschrift: Sessions zählt der [Retro-Auslöser](../../../docs/kaizen/process.md#KPR-retro-trigger)
   aus der Git-Historie. Je Defekt – genauer: je **Ursache**, mehrere falsche Ergebnisse aus
   einer Ursache sind ein Eintrag ([Ein LL = eine Ursache](../../../docs/kaizen/process.md#KPR-zaehleinheit)):

   - **Stufe und `seit`** nach der [Reichweite](../../../docs/kaizen/process.md#KPR-reichweite): Hat
     das falsche Ergebnis die Grenze überschritten (committet, in Betrieb gewirkt, dem User
     übergeben)? Wenn ja, in welcher Session zuerst – bei Aussagen zeigt es der Verlauf, bei Code
     und Doku Git: `git log -S '<falsche Stelle>' --format='%h %ad %s' --date=short -- <datei>`
     nennt den einführenden Commit (der älteste unten), `git log --reverse --ancestry-path
     <commit>^..HEAD --grep='^Session-Ende:' --format='%(trailers:key=Session-Ende,valueonly)' |
     head -1` dessen Session. `seit ?` nur mit Begründung.
   - **Gefunden durch** – der Schritt, der es fand; wo erkennbar `durchgelassen von`.
   - **Tätigkeit und Fehlgriff** nach den Tabellen und Entscheidungsregeln in
     [Tätigkeit und Fehlgriff](../../../docs/kaizen/process.md#KPR-taetigkeit-fehlgriff) – je ein
     Wert, beim Fehlgriff der erste in der Prüfreihenfolge.
   - **Ursache am Log belegen**, nicht aus der Erinnerung
     ([Ursache](../../../docs/kaizen/process.md#KPR-ursache)): War die zuständige Regel nach dem
     letzten Compact geladen (Read, `doc get`, Skill, Werkzeughilfe, Subagenten-Auftrag)? Gibt es
     für den konkreten Fall überhaupt eine Regel? Betrifft die Ursache eine Regel, deren Anker
     nennen. Ob er geladen war: `python3 -m prozesscode.regelquellen <session> [--agent <id>]
     --anker <ANKER> --bis <Zeile>` – die Ausgabezeile ist der Beleg im `(geprüft: …)`.
   - **Wiederholung suchen, nicht schätzen** ([warum nach Merkmalen](../../../docs/kaizen/process.md#KPR-reaktion)):
     `python3 -m prozesscode.lessons list --anker <ANKER> --fehlgriff <FEHLGRIFF> [--taetigkeit …]`,
     `grep` nach Werkzeug, Datei, Mechanismus in `lessons_learned.md` und den Archivdateien, dazu
     die Maßnahmen-Titel
     (`python3 -m prozesscode.cm list`, 1–3 Kandidaten per `cm get` im Volltext prüfen – die Datei
     ist über 100 KB). Prüfsatz: Hätte eine wirksame Behebung des früheren Falls diesen verhindert?
   - **Reagieren** nach der [Reaktions-Tabelle](../../../docs/kaizen/process.md#KPR-reaktion): Folgen
     eingedämmt (bei DURCHGERUTSCHT auch, was seit `S<NNN>` darauf aufbaute)? Rückfall an der
     Maßnahme vermerkt, die genau diese Situation verhindern soll – mit der LL-ID, die der Eintrag bekommt
     (bei `--cm-bezug` prüft das Script den Vermerk und nennt die ID)? Maßnahme nach der
     [Wahl der Maßnahme](../../../docs/kaizen/process.md#KPR-massnahme) umgesetzt, vorher
     [gegengelesen](../../agents/gegenleser.md#GGL-einsatz) – oder begründet
     keine, oder offene Maßnahme mit Termin? Erst danach schreiben: Der Eintrag nennt, was geschah,
     nicht was geschehen soll.

   **Per Script schreiben**, nicht per Edit – das vergibt die ID, findet den Session-Abschnitt (oder
   legt ihn an), erzeugt die Feldfolge (Format: Header von `docs/kaizen/lessons_learned.md`) und
   weist unzulässige Kombinationen ab – etwa einen fehlenden Anker oder `seit` bei GEFANGEN:
   ```
   python3 -m prozesscode.lessons add --titel "…" --quelle Orchestrator \
       --stufe DURCHGERUTSCHT --seit S158 --grenze "an den User" --gefunden-durch USER \
       --taetigkeit AUSSAGE --fehlgriff UNVOLLSTÄNDIG \
       --ursache "NICHT IM KONTEXT" --anker CLS-lessons \
       --beleg "Session-Log: Abschnitt nach dem Compact nicht geladen" \
       --was "…" --warum "…" --behandelt "Rückfall an CM-S116-1 vermerkt, …" --cm-bezug CM-S116-1
   ```
   Bestehende Einträge nachlesen, auch archivierte: `python3 -m prozesscode.lessons get LL-SNNN-N`.

5. <a id="CLS-projekt-status"></a>Projekt-Status aktualisieren:
   - **`docs/AGENT_MEMORY.md` schlank halten** – wird bei jedem Session-Start voll injiziert (jede Zeile kostet Token). Leitfrage: „Welche Info braucht JEDER Agent beim Start, um den Projektstatus einzuordnen?" Nur: **Phase**, **Aktuelle Story**, **Nächste Prioritäten**.
     - **Nächsten Lauf nicht von Hand pflegen:** Der Platzhalter `{{NEXT_RUN}}` in der Kopfzeile `**Nächster Lauf:**` wird beim Session-Start automatisch zum nächsten offenen Lauf aufgelöst (`next_run.py`; Mechanik: ADR-S041-7) – stehen lassen.
     - **Prioritäten im Format der Datei:** Jeder Punkt unter „Nächste Prioritäten" folgt dem Format-Kommentar am Kopf von `AGENT_MEMORY.md` (Titel · `Fällig:` · Quelle · Done) – `session-agenda.py` liest daraus Kurzform und Fälligkeit. Ein Punkt, der vor allem anderen dran ist (auch ein Lauf außer der Reihe), trägt `Fällig: jetzt`; nach Umsetzung entfernen.
   - **Ausgelagert (nicht in AGENT_MEMORY, eigene Datei pflegen):** Technische Schuld → `docs/tech-debt.md`; offene Fragen/geparkte Diskussionen → `docs/open-questions.md`. Beide haben eigene Eintrag-Formate (Header der jeweiligen Datei).
   - **Story- und Phasenwechsel nicht von Hand eintragen:** Hat die erreichte Phase Stories ohne Feature-Datei oder ist sie abgeschlossen, meldet das `{{NEXT_RUN}}` und stellt es die Agenda als nächste Aufgabe (`next_run.py --phase-status`). `**Phase:**` erst nach dem Phasen-Review umstellen – die Meldung hält sich bis dahin.

6. <a id="CLS-umwege"></a>Umwege – **jede Abweichung und Sackgasse der Session**, bevor sie in
   die Commit-Nachricht kommt. Ein notierter Umweg ohne Ursachenprüfung wiederholt sich: Die
   mutmut-Sperrklinke stand in vier Session-Commits nacheinander als Abweichung, untersucht wurde
   sie nie – behoben hat es ein Versions-Update. Je Umweg drei Fragen:

   1. **Bekannt?** Nach dem *Ort* suchen – Werkzeug, Modul, Datei –, unabhängig davon, ob dort
      schon eine Ursache steht:
      ```
      git log -i --grep=<Ort> --format='--- %h S%(trailers:key=Session-Ende,valueonly,separator=)%n%B' | grep -i -e '^--- ' -e '<Ort>'
      grep -rn -i <Ort> docs/kaizen/observations.md docs/kaizen/archive/ docs/tech-debt.md
      ```
      Ein Treffer heißt: Der Umweg ist wiederholt – aufgeschoben wird er dann nur, wenn der User
      es entscheidet.
   2. **Ursache?** Klären, nicht vermuten: Läuft die aktuelle Version, nennen Changelog oder
      Issue-Tracker den Fehler? Bei Laufzeit die Zeit je Einheit und Ausgang aufschlüsseln; sonst
      den Code lesen. Festgehalten als `Ursache: <…> (geprüft: …)` oder
      `Ursache: ungeklärt (geprüft: …)`. Das „geprüft" ist Pflicht: „Das Werkzeug kann das nicht"
      ist auch eine Ursache – eine, die nichts geprüft hat.
   3. **Folge?** `Folge: behoben` (jetzt – der Normalfall bei verstandener Ursache),
      `Folge: <OBS-/TD-ID>` (dort erzwingt der `Aufschubgrund` das Warum; Ablage nach der
      [Ablage-Tabelle](../../../AGENTS.md#CLA-ablage)) oder `Folge: entfällt: <Grund>` (etwa eine
      Sackgasse, die ein anderer Weg erledigt hat und die nichts hinterlässt).

   Der `commit-msg`-Hook blockt jeden Punkt unter „Abweichung(en):" und „Sackgasse(n):" ohne
   `Ursache:` und `Folge:` – er prüft, dass die Felder dastehen, nicht ob sie taugen. Subagenten
   liefern dieselben Felder in ihrem Abschnitt „Prozessverbesserung" (`implementing-scenario`).

7. <a id="CLS-abschluss-commit"></a>Abschluss-Commit – **Pflicht, letzter Schritt**:
   Der Commit **ist** die Session-Historie. Committet wird über den Skill `committing` –
   Gesamtprüfung des Diffs, Befehl, Freigabe. Die Nachricht hat diese Form:
   ```
   <Betreff: was sich geändert hat, höchstens 72 Zeichen>

   <Rumpf: siehe Inhaltsregel>

   Session-Ende: <NNN>
   Co-Authored-By: <MODELLNAME> <noreply@anthropic.com>
   ```
   **`Session-Ende: <NNN>` ist keine Zierde.** Daraus leitet `repo_kontext.current_session()`
   die Session-Nummer ab, und daran hängt **jede** Tracker-ID. Nur der Abschluss-Commit trägt
   sie; Zwischen-Commits nicht – ein Commit gehört zu der Session, deren Marke als nächste
   folgt.

   Die Marke steht **im letzten Absatz, ohne Leerzeile zu den übrigen Trailern**: Git erkennt
   nur den letzten Block als Trailer-Block, und davor bliebe sie für
   `git log --format='%(trailers:key=Session-Ende,valueonly=true)'` unsichtbar – der Abruf
   lieferte still leer, während die grep-basierte Nummernableitung weiterliefe. Ein
   `commit-msg`-Hook prüft das mit, dazu Betreff-Länge, Schreibweise, Eindeutigkeit und Nummer
   der Marke, einen nicht-leeren Rumpf und Ursache und Folge je Umweg.

   **Inhaltsregel.** In den Rumpf gehört, was in dieser Session entstand und **in keiner Datei
   gelandet ist**. Detailtiefe richtet sich nach der Bedeutung, nicht nach dem Aufwand – genau
   diese Verwechslung machte die früheren Session-Dateien lang und inhaltsarm. Weil sich erst
   rückblickend zeigt, was wichtig war, läuft der Filter über das, was sicher **nicht**
   hineingehört:

   - Inhalt, der einen Ort in der [Ablage-Tabelle](../../../AGENTS.md#CLA-ablage) hat – ADR, OBS,
     TD, OQ, Guideline, Docstring. Eine ID im Fließtext ist in Ordnung, wenn der Satz sie
     braucht; eine Aufzählung erzeugter IDs nie – welche Einträge wann entstanden, sagt die ID
   - Was der Diff zeigt: Dateilisten, Zeilen- und Testzahlen, Umbenennungen
   - Erfüllte Voraussetzungen: grüne Tests, saubere Gates, eingehaltene Guidelines
   - Review-Findings – umgesetzte stehen im Code, falsche sind wertlos (ein *Muster* daraus ist ein OBS)
   - Vorwärtsgerichteter Zustand → `AGENT_MEMORY` „Nächste Prioritäten"
   - Ablauf-Nacherzählung („zuerst … dann …") und Bewertungen („sauber gelöst", „deutlich robuster")

   Der Rumpf beginnt immer mit einem **kurzen Absatz Orientierung** – worum ging es, warum war
   es eine Session wert. Danach, sofern es vorkam:

   - **Sackgassen mit Kosten:** was versucht wurde und woran es scheiterte – mit Ursache und Folge ([Umwege](#CLS-umwege))
   - **Abweichungen** von den Voraussetzungen oben: roter Test, übersprungenes Gate, bewusst nicht gelaufene Prüfung – ebenso
   - **Bewusst Weggelassenes** unterhalb der TD/OQ-Schwelle
   - **Ein Urteil des Users, das Richtung setzt**, aber weder Regel noch Tracker-Eintrag ist –
     einschließlich eines abgelehnten Review-Findings, wenn die Ablehnung nicht trivial war
   - **Ein nicht offensichtlicher Zusammenhang** zwischen den Änderungen dieses Commits

   Trifft nichts davon zu, endet der Rumpf nach dem Orientierungsabsatz. Zwei, drei Sätze sind
   dann das richtige Ergebnis, kein Mangel.

   Alles, was zur Session gehört, gehört in diesen Commit.
