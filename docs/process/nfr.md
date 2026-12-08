# Non-Functional Requirements & Definition of Done

<!--
wann-lesen: Nach jedem Feature und vor einem Phasen-Abschluss (Definition of Done), bei Fragen zu Performance/Security/Accessibility
kritische-regeln:
  - Alle Gates der Definition of Done sind Pflicht – kein Gate darf übersprungen werden
  - Mutation Testing 100% ist Teil des [Implementierungs-Gates](#NFR-gate-implementierung) (Umgang mit Survivors: [Welcher Survivor bekommt welche Reaktion?](tdd-process.md#TDD-survivor-entscheidung))
  - Das Gate [Learnings & Dokumentation](#NFR-gate-learnings) ist kein optionaler Nachklapp – es ist Pflicht
-->

<a id="NFR-inhalt"></a>
## Inhalt

| Abschnitt | Inhalt | Wann lesen |
|-----------|--------|------------|
| [Definition of Done](#NFR-dod) | 4 Gates: Implementierung → Autor-Review → Review-Agenten → Learnings/Doku; Periodisches Review | Nach jedem Feature und bei Phasen-Abschluss |
| [Performance](#NFR-performance) | Metrik-Tabelle: Seitenwechsel, Button-Feedback, API-Latenzen, Lighthouse | Bei Performance-Fragen oder -Optimierungen |
| [Accessibility](#NFR-accessibility) | Best Practices: semantisches HTML, Touch-Targets, Kontraste | Bei Frontend-Implementierungen |
| [Browser & Device Compatibility](#NFR-browser-compat) | Unterstützte Browser, Viewport-Prioritäten | Bei Frontend-Implementierungen |
| [Security](#NFR-security) | HTTPS, Hashing, SQL-Injection, XSS, CSRF | Bei Auth/Security-relevantem Code |
| [Reliability](#NFR-reliability) | ACID, Offline-Queue, Fehlermeldungen | Bei Fehlerbehandlung oder Offline-Features |
| [Observability](#NFR-observability) | Logging von Fehlern, Ausgabeziel, Abgrenzung zu sensiblen Daten | Bevor Code etwas loggt oder sich auf ein Log beruft |
| [Code-Qualität](#NFR-code-qualitaet) | Nullable Reference Types, Cyclomatic Complexity, Duplicate Code | Als Hintergrund zu Review-Findings |

> **Wann lesen:** Als Checkliste vor einem PR / Phasen-Abschluss, oder bei Fragen zu Performance/Security/Accessibility.

---

<a id="NFR-dod"></a>
## Definition of Done

Ein Feature gilt als "Done" wenn **alle** Punkte abgehakt sind. Kein Punkt darf übersprungen werden.

<a id="NFR-gate-implementierung"></a>
### Gate: Implementierung

- [ ] **TDD [RED](tdd-process.md#TDD-red):** Test geschrieben und Fehlschlag bestätigt (*"schlägt fehl mit: ..."*)
- [ ] **TDD [GREEN](tdd-process.md#TDD-green):** Minimale Implementierung, Tests grün bestätigt
- [ ] **TDD [REFACTOR](tdd-process.md#TDD-refactor):** Refactoring-Checkliste durchgegangen, Ergebnis dokumentiert
- [ ] Unit Tests grün, Integration Tests grün (falls API-Endpoint)
- [ ] Mutation Testing durchgeführt (Ziel: 100%; Survivors nach [Welcher Survivor bekommt welche Reaktion?](tdd-process.md#TDD-survivor-entscheidung))
- [ ] API in Swagger dokumentiert (falls Endpoint)
- [ ] Frontend-UI implementiert (falls relevant)
- [ ] Manueller Smoke-Test

<a id="NFR-gate-autor-review"></a>
### Gate: Autor-Review (vor Review-Agent)

- [ ] Autor-Checkliste aus `docs/process/review-checklist.md` durchgegangen (alle Abschnitte, deren „Wann lesen" zutrifft)
- [ ] Alle ❌-Findings sofort gefixt

<a id="NFR-gate-review-agenten"></a>
### Gate: Review-Agenten (PFLICHT, kein Überspringen)

Welche Agenten bei welchem Scope laufen, regelt allein die Scope-Matrix im Skill `review-code`.

- [ ] Alle Agenten laut Scope-Matrix beauftragt (Begründung, wenn einer ausgelassen wird)
- [ ] Nach jeder Code-Änderung: betroffene Agenten erneut ausgeführt (mit Begründung für ausgelassene)
- [ ] Wiederholung, bis eine Runde keinen Defekt und keinen Regelverstoß mehr bringt ([Finding-Klassen](../../.claude/skills/review-code/SKILL.md#RVC-finding-klassen))
- [ ] Defekte und Regelverstöße umgesetzt, Abwägungen entschieden und an der Stelle begründet; Findings einer späteren Phase vom User entschieden (`implementing-scenario` → Abschluss)
- [ ] Am Ende einer Story-Stufe: [Design-Review](../../.claude/skills/implementing-scenario/SKILL.md#IMP-design-review) durchgeführt, Vorschläge vom User entschieden

<a id="NFR-gate-learnings"></a>
### Gate: Learnings & Dokumentation (PFLICHT)

- [ ] Jeder Defekt der Session in `docs/kaizen/lessons_learned.md` erfasst, mit Behandlung; keine Defekte → kein Eintrag
- [ ] **Dokumentations-Änderungsvorschläge:** Für jede Kern-Dokument-Datei explizit geprüft: Anpassung nötig? Falls ja: Änderung dem User **vorschlagen** und auf Bestätigung warten – nicht eigenständig anpassen.
- [ ] Projekt-Status und Commit über den Skill `closing-session` (dort: was in `AGENT_MEMORY.md` von Hand gepflegt wird und was nicht, Form des Abschluss-Commits)
- [ ] Migrations erstellt (falls DB-Änderungen)

<a id="NFR-periodisches-review"></a>
### Periodisches Review (Phasen-Abschluss)

Am Ende jeder Phase (SKELETON, MVP, V1, ...) zusätzlich:

- [ ] **Großes Code-Review:** Alle Review-Agenten auf das gesamte neue Code-Delta der Phase laufen lassen (nicht nur geänderte Dateien), dazu den `design-auditor` über die ganze Phase – wie beim [Design-Review](../../.claude/skills/implementing-scenario/SKILL.md#IMP-design-review) einer Story-Stufe, nur über alle Stories
- [ ] **Dokumentations-Konsistenz:** Alle Kern-Dokumente auf Veralterung prüfen (Specs, Glossar, Architecture)

<a id="NFR-non-functional"></a>
### Non-Functional (gilt immer)

- [ ] Performance: UI-Interaktionen < 100ms (Optimistic UI)
- [ ] Responsiveness: Mobile getestet (375px–428px) – Sichtprüfung über die E2E-Szenarien:
  `python3 -m prozesscode.playwright-test --filter <Szenario> --handybreite 375` legt je Test
  die Bilder des Laufs ab (Pfad im Verdikt)
- [ ] Error Handling: Nutzerfreundliche Fehlermeldungen (kein Stack-Trace für User)
- [ ] Security: Input-Validierung, keine XSS/SQL-Injection-Risiken

---

<a id="NFR-performance"></a>
## Performance

| Metrik | Ziel |
|--------|------|
| Seitenwechsel | < 300ms (Optimistic UI, Skeleton Screens) |
| Button-Feedback | < 100ms |
| GET /shopping-list | < 200ms (p95) |
| Planungs-Algorithmus | < 2000ms (p95) |
| Einkaufsliste offline | Instant (IndexedDB, kein Server-Roundtrip) |
| First Contentful Paint | < 1.5s |
| Lighthouse Score | > 90 |

**Best Practices:** Optimistic UI, Code-Splitting per Route, Lazy Loading, Debouncing bei Suchen.

---

<a id="NFR-accessibility"></a>
## Accessibility

Kein WCAG-Compliance-Ziel – aber Best Practices als Nebeneffekt guten Designs:
- Semantisches HTML (`<button>`, `<nav>`, `<main>`)
- Touch-Targets ≥ 44×44px (besser: 80×80px für Einkaufslisten-Kacheln)
- Ausreichende Kontraste für Lesbarkeit
- Keyboard-Navigation in logischer Reihenfolge

---

<a id="NFR-browser-compat"></a>
## Browser & Device Compatibility

**Unterstützte Browser:** Chrome/Edge (letzte 2), Firefox (letzte 2), Safari iOS (letzte 2). Kein IE11.

| Gerät | Viewport | Priorität |
|-------|---------|-----------|
| Smartphones | 320–767px | Primär (Einkauf + Kochen) |
| Tablets | 768–1023px | Sekundär |
| Desktop | 1024px+ | Funktional |

---

<a id="NFR-security"></a>
## Security

- HTTPS erzwungen (Produktion); localhost ohne HTTPS OK (Development)
- Passwort-Hashing: ASP.NET Core Identity Defaults (PBKDF2)
- SQL-Injection: EF Core parametrisiert automatisch
- XSS: Framework-Defaults + Content Security Policy
- CSRF: ASP.NET Core Anti-Forgery Tokens
- Sensitive Daten nicht loggen
- Fehlerantworten enthalten keine technischen Details – keine Stack-Traces, internen Pfade
  oder SQL-Fragmente im Response-Body (ab MVP). Der Stack-Trace **soll** serverseitig geloggt
  werden (kein Widerspruch zu „Sensitive Daten nicht loggen" – gemeint sind dort Nutzerdaten
  und Credentials); frei davon bleibt allein die HTTP-Antwort. Das Gegenstück auf Anzeige-Seite
  steht unter Reliability („Frontend zeigt … keine technischen Stack-Traces") – beide sind
  nötig: der Server sendet nichts Sensibles, und die UI zeigt nichts an, was doch käme.

---

<a id="NFR-reliability"></a>
## Reliability

- ACID-Transaktionen für DB-Operationen
- Offline-Queue synchronisiert bei Reconnect (ab MVP)
- Frontend zeigt nutzerfreundliche Fehlermeldungen, keine technischen Stack-Traces
- Bei Netzwerk-Fehler: Offline-Bereich zeigt Hinweis, crasht aber nicht

---

<a id="NFR-observability"></a>
## Observability

- **Unbehandelte Exceptions werden serverseitig mit vollständigem Stack-Trace geloggt** (ADR-S112-1).
  Die HTTP-Antwort bleibt frei davon – siehe Security. Beides gehört zusammen: Der Fehler geht nicht
  verloren, er geht nur nicht an den Client.
- **Ausgabeziel ist stdout.** Persistenz, Rotation und Aggregation verantwortet die Laufzeitumgebung
  (Container-Runtime), nicht die Anwendung – kein selbstverwalteter Dateipfad, keine eigene Rotation.
- **Abgrenzung zu „Sensitive Daten nicht loggen" (Security):** Dort sind Nutzerdaten und Credentials
  gemeint. Exception-Meldungen können Eingabewerte mitführen; bei den aktuellen Daten (Zutatennamen,
  Mengen) ist das unkritisch. **Vor Auth und personenbezogenen Daten neu bewerten.**

**Offen:** Welche Ereignisse über unbehandelte Exceptions hinaus geloggt werden (Requests, DB-Fehler,
später Auth-Ereignisse) und ob Korrelations-IDs nötig sind – zu entscheiden mit der ersten Aufgabe, die
Nachvollziehbarkeit über einen einzelnen Request hinaus braucht.

---

<a id="NFR-code-qualitaet"></a>
## Code-Qualität

- **Nullable Reference Types** – aktiviert global, Warnings als Errors
- **Cyclomatic Complexity** < 10 pro Methode
- **Keine** Duplicate Code Blocks > 5 Zeilen
- `Directory.Build.props` erzwingt Latest C# Language Version
