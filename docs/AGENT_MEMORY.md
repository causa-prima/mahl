# Agent Memory – Mahl

**Phase:** SKELETON 🔄
**Aktuelle Story:** US-303 (Artikel abhaken)
**Nächster Lauf:** {{NEXT_RUN}}

---

<!--
„Nächste Prioritäten" ist der **Terminplan**, nicht der Inhalt. Jeder Eintrag hat genau vier
Teile und passt in zwei bis drei Zeilen:

  - **<Titel>** — `Fällig: <Anker>` · Quelle: <Zeiger auf den besitzenden Tracker> · Done: <Kriterium>

**TD-Punkte stehen kurz** – nur ID und Done-Kriterium, den Rest löst `session-agenda.py`
beim Rendern aus `tech-debt.md` auf (`td_entry.memory_aufloesen`):

  - TD-S089-1 · Done: <Kriterium>

  Titel und Fälligkeit stünden sonst hier ein zweites Mal und könnten driften; beim Beheben
  der Schuld wären zwei Dateien zu räumen (OBS-S118-1). Was hier bleibt, ist genau das, was
  es nur hier gibt: die **Rangfolge** (durch die Position in der Liste) und das
  **Done-Kriterium** (im TD-Format kein Feld). Erzeugt und entfernt wird der Punkt von
  `td.py add|set|remove` – nicht von Hand. Folge: Der Punkt trägt den Titel des TD-Eintrags,
  nicht einen eigens formulierten; die Handlungsrichtung gehört ins Done-Kriterium.
  Ein Platzhalter ohne TD-Eintrag wird beim Rendern sichtbar als Warnung ausgewiesen.

Alle übrigen Punkte (OBS, ADR, Story, offene Fragen) stehen weiterhin voll ausgeschrieben:

  1. **Titel** – fettgesetzter Vorspann, wird von `session-agenda.py` als Kurzform gelesen.
  2. **Fällig** – dieselbe Anker-Grammatik wie in `docs/tech-debt.md` (kanonisch dort im Header
     und in `prozesscode/td_anchors.py`), inklusive der Bedeutung von `jetzt` („sofort" –
     kein Ereignis steht mehr aus). Hier steuert der Anker zusätzlich die Vorlage: Nur ein
     Punkt mit `jetzt` kann den Aufgaben-Slot beanspruchen. Er bedeutet **nicht**, dass der
     Punkt überfällig sei – dass er hinter Retro und OBS-Drain wartet, ist die designte
     Rangfolge.
  3. **Quelle** – ein Befehl oder Pfad, unter dem der Volltext liegt. **Kein Volltext hier.**
     Bis S116 trug diese Liste die vollständige Begründung jedes Punktes (6.395 Bytes, bei
     jedem Session-Start injiziert), obwohl je Session höchstens einer bearbeitet wird – und
     verletzte damit die Regel „Kurzzusammenfassung ja, Kopie nein" (OBS-S116-2).
  4. **Done** – woran man erkennt, dass der Punkt erledigt ist.

Ein Punkt mit `Fällig: jetzt` beansprucht die „Nächste Aufgabe" der Session (hinter
Retro und vollem OBS-Drain). Gezeigt wird dann der erste `jetzt`-Punkt in Dokumentreihenfolge
im Volltext, alle übrigen nur als Titel + Fälligkeit – die Reihenfolge hier ist also die
Auswahl. TD-Einträge mit
`**Fällig:** jetzt` MÜSSEN hier auftauchen – `check-td-capture.py` prüft das.
-->

## Nächste Prioritäten

- **Testebene erst bei der Umsetzung: Kopf-Regel-Vermerke werden Szenarien (vor US-303 run-5)** — `Fällig: jetzt` · Quelle: `docs/kaizen/archive/observations_archive.md` → OBS-S154-5 (Feld Entscheidung: Konzept samt Gegenleser-Nachträgen). Lösung: Jedes Verhalten wird Szenario; die Ebene wählt der Haupt-Thread im Architektur-Check je Szenario, Standard E2E. Erst wenn feststeht, dass E2E nicht geht, wird ein Grund aus der geschlossenen Liste genannt (nicht deterministisch über die Oberfläche herstellbar / bräuchte einen Eingriff, den das Produkt nicht hat / Abwesenheit über Zeit) – die Liste ist kein Kriterium dafür, ob E2E geht. Kennzeichen im Test als eigene Zeile `// Ebene: <Komponente|Integration> – <Grund>`; next_run, check-e2e-scenario-ref und td_anchors erkennen es; die 16 alten Vermerke werden migriert · Done: Regeln (e2e-testing, implementing-scenario, scenario-clustering, gherkin-workshop, test-quality-auditor, ADR zu S041-7/S106-3) und Werkzeuge per TDD mit Ratchet umgestellt, Bestand migriert, Gate-Ausgabe der Kopf-Regeln entfernt; US-303 run-5 ist der erste Anwendungsfall.
- **Story-Schnitt sichten, fachlicher Index, Workshop-Schritt „Verwandte Stories“ (vor dem nächsten Gherkin-Workshop)** — `Fällig: S167` · Quelle: `docs/kaizen/countermeasures.md` → CM-S164-1 · Done: Alle Stories gesichtet und je Gruppe verwandter Stories vom User entschieden; Index Entität × Operation in `docs/stories/user-stories.md`; `gherkin-workshop` legt verwandte Stories per Skript vor; CM-S164-1 auf AKTIV.
- **Pilot Prämissenliste mit blindem Abgleich durch den Gegenleser** — `Fällig: S167` · Quelle: `docs/kaizen/countermeasures.md` → CM-S163-1 (Aufbau, Fälle, Messgrößen dort) · Done: Acht bekannte Fälle am damaligen Commit gelaufen, Prämissendateien ohne Kenntnis des Defekts gebaut; Treffer, Kosten je Lauf und Kontrolllauf auf die Defekte des Gegenleser-Pilots S156 dem User vorgelegt; er hat über Einbau (ersetzen oder hinzu) entschieden; CM-S163-1 auf AKTIV oder begründet verworfen.
- **Klick auf eine Tracker-ID zeigt den ganzen Eintrag in einem Pane (erst Machbarkeitsprobe)** — `Fällig: S170` · Quelle: `docs/kaizen/archive/observations_archive.md` → OBS-S160-1 (Drain S163, User-Wahl: erst Titel in der Anzeige – gebaut als `hooks/zeige-tracker-titel.py` –, dann der Klick) · Done: Belegt, ob ein Mod einen Klick auf Text im Verlauf abfangen kann (Mod-API: Markierungen am Verlauf, `scope`-Hover-Gruppen); trägt es, zeigt ein Mod den Volltext des angeklickten Eintrags im Pane – Grenze beachten: ein Pane neben dem Prompt scrollt nicht (`docs/process/claude-code-anknuepfung.md`, Zeile „Mods"); trägt es nicht, ist das mit Beleg dem User gemeldet.
- **Wirkung des PLANUNG-Halts nachzählen (Schicht-Subagenten)** — `Fällig: S174` · Quelle: `docs/kaizen/archive/observations_archive.md` → OBS-S153-4 (Drain S169: Agentdefinitionen und Erstauftrag in implementing-scenario sagen jetzt „PLANUNG per SubagentHandback, vorher keine Datei ändern"; vorher 5 von 10 Erstläufen mit Dateiänderung vor der ersten Rückgabe) · Done: Für alle Erstläufe von `*-layer-implementer` seit S169 an den Subagenten-Logs gezählt (meta.json `agentType`/`description`; Reihenfolge erster Edit/Write vs. erster SubagentHandback), dem User vorgelegt; bricht der Halt weiter, entscheidet er über eine Hook-Sperre (Schwierigkeit: Fix-Runden sicher ausnehmen).
- **Zählabgleich Beispielzeilen ↔ Testfälle bei `// Beispiel: alle`** — `Fällig: S170` · Quelle: `docs/kaizen/archive/observations_archive.md` → OBS-S147-1 (Drain S163, User-Wahl K2; Sichtung: 128 Zeilen in 31 Tests, ein Literalabgleich im Hook meldete 36 – nur umgeformte Daten, verworfen) · Done: Nach dem Testlauf vergleicht ein Werkzeug (qa-check oder Wrapper) je Test mit `// Beispiel: alle` die Zahl der ausgeführten Fälle mit der Zahl der Tabellenzeilen des Grundrisses – für xUnit, vitest und Playwright – und meldet eine Abweichung als Fehler; fängt eine vergessene Zeile, nicht eine falsch zugeordnete (dafür bräuchte jeder Testfall den Namen seiner Beispielzeile).
- **Probelauf Code Mode** — `Fällig: Phase:MVP` · Quelle: `docs/process/probelauf-code-mode.md` (pausiert, wartet auf Claude Code: `/remote-control` im Code Mode; der Claude-Code-Abgleich der monatlichen Durchsicht setzt den Punkt dann auf `jetzt`, MVP ist nur der Backstop; Start mit `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1 claude` in einer Prozess-Code-Session) · Done: Vorprüfungen und Arbeitsphase gelaufen, User hat entschieden, Folgearbeiten erfasst, Plan gelöscht.
- **Mutanten sichten, Stufe 2: schreibende Tracker-Werkzeuge** — `Fällig: S147` · Quelle: `docs/guidelines/coding-guideline-python.md#CGP-mutanten-sichten`; Module `obs`, `td`, `oq`, `lessons`, `decisions`, `tracker`, `tracker_preview`, `obs_entry`, `td_entry`, `oq_entry`, `lessons_entry`, `tracker_entry` · Done: Je Modul überlebt kein Mutant mit Folge mehr (`mutmut-run --mutate prozesscode.<modul> --ratchet`), offene sind begründet.
- **Mutanten sichten, Stufe 3: Produktcode-Guards** — `Fällig: S148` · Quelle: wie Stufe 2; Module `hooks.checks.immutability`, `immutability_strict`, `throw_check`, `constructors`, `primitives`, `test_patterns`, `common` · Done: wie Stufe 2.
- **Mutanten sichten, Stufe 4: Berichte und übrige Werkzeuge** — `Fällig: S149` · Quelle: wie Stufe 2; alle Module, die in `prozesscode/mutation-baseline.json` danach noch unter 90 % stehen (u. a. `retro_report`, `session-agenda`, `read-breakdown`, `tool-usage`, `guard-stats`) · Done: wie Stufe 2.
- **Visuelle Konsistenz-Guideline erweitern** — `Fällig: Phase:MVP` · Quelle: `docs/guidelines/coding-guideline-ux.md` → Visuelle Baseline · Done: Spacing/Hierarchie/Farbe sind dort als System geregelt und im Theme verankert.
