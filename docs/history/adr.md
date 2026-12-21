# Architecture Decision Records

<!--
wann-lesen: Bevor eine Entscheidung getroffen wird die bereits getroffene Entscheidungen
            berühren könnte. Vor dem Schreiben von Tags:
            `python3 -m prozesscode.decisions tags` ausführen – listet alle
            verwendeten Kategorien und Tags.
aufnahmebedingung: Hier steht eine **entschiedene** Sache am Produkt (Code + Build-/Test-Kette),
            von der nach Behebung oder Ablösung ein **terminaler Rest** bleibt – etwas, das ohne
            diesen Eintrag unverständlich wäre. Operativer Test (Kurzfassung; kanonischer Wortlaut
            in `AGENTS.md`): „Ist die Sache erledigt – bleibt dann etwas zu erklären übrig?"
            Ja → hierher (der Eintrag wird `Superseded` und bleibt stehen).
            Nein → `docs/tech-debt.md`. Noch nicht entschieden → `docs/open-questions.md`.
            Trägt eine Entscheidung einen Aufschub, gehört der Aufschub-Teil als eigener Eintrag
            nach `docs/tech-debt.md` – eine ADR trägt keinen Aufschub. Bei **neu** erfassten
            Einträgen mechanisch geprüft: `prozesscode/hooks/check-adr-capture.py` blockt
            Aufschub-Vokabular (Escape für bewusste Einzelfälle: `adr-ok`-Marker im Eintrag).
            Abgrenzung ADR/TD/OQ kanonisch: [„Ablage: in welchen Tracker gehört dieser Eintrag?"](../../AGENTS.md#CLA-ablage)
lifecycle:  Bewusste Abweichung von der Lehrmeinung (dort: ADRs nie löschen, nur `Superseded`).
            Eine ADR, die je **gegolten** hat, bleibt als `Superseded` stehen, weil sie
            Projekthistorie erklärt – auch ohne verbliebene Anwendungsstelle. Eine ADR, die **nie**
            angewendet wurde, erklärt nichts und wird gelöscht (Präzedenz S108: ADR-S000-3). Im
            Zweifel behalten. Kein `Rejected`-Archiv.
kritische-regeln:
  - Jede selbst getroffene technische Entscheidung hier dokumentieren
  - Format: Status + Tags + Entscheidung + Begründung + Verworfen
  - Neue Tags nur nach Prozess (siehe oben) und Freigabe
-->

> Archiv aller technischen Entscheidungen. Discovery via `python3 -m prozesscode.decisions list`.
> Historisch überholte Einträge: `docs/history/decisions-archive.md`

---

> Gefilterte Suche: `python3 -m prozesscode.decisions list --tag resource:ingredients`
> Cross-cutting ADRs: `python3 -m prozesscode.decisions list --tag scope:cross-cutting`

---

## Architektur & Prozess

### ADR-S041-1: Hexagonal Architecture / Ports & Adapters

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:hexagonal

**Entscheidung:** Die Anwendung ist ein Hexagon mit klar definierten Ports: HTTP-Endpoints (eingehender Port) und DbContext (ausgehender Port). Tests exercisen die Anwendung ausschließlich über diese Ports – kein direkter Zugriff auf Server-Interna aus Tests.

**Verworfen:** Black-Box-Tests via InternalsVisibleTo – verletzt das Prinzip, da interne Typen direkt referenziert werden.

---

### ADR-S041-2: Infrastructure Layer als eigenes Projekt (mahl.Infrastructure)

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:hexagonal, tooling:build

**Entscheidung:** `MahlDbContext` und alle `*DbType`-Klassen ziehen in ein eigenes Projekt `mahl.Infrastructure` (public by design – sie sind der ausgehende Port). `mahl.Server` (Endpoints, Domain, DTOs) bleibt vollständig internal. Kein `InternalsVisibleTo` nötig – Tests referenzieren `mahl.Infrastructure` direkt.

**Verworfen:** `InternalsVisibleTo` – "fake encapsulation"; verletzt das Prinzip, während es Compliance vortäuscht.

---

### ADR-S041-3: Domain-Typen sind internal, keine direkten Unit-Tests

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:domain-type, testing:integration-test

**Entscheidung:** Alle Domain-Typen sind `internal`. Keine dedizierten Unit-Tests für Domain-Typen – ihr Verhalten wird vollständig über Endpoint-Integration-Tests abgedeckt. In einer Application (nicht Library) ist die HTTP-API die öffentliche Schnittstelle, nicht die Domain-Klassen.

---

### ADR-S041-4: BDD/Gherkin als Standard für E2E-Tests

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:gherkin, testing:e2e

**Entscheidung:** `.feature`-Dateien (Gherkin) sind die **dokumentarische** Spec – kein separates Spec-Dokument, kein BDD-Runner. Playwright (TypeScript) ist der ausführbare äußere Loop und trägt `@US-ID`-Tags im describe/test-Namen.

**Verworfen:** SpecFlow/Reqnroll – läuft nur in C#, kann damit nur die API testen, nicht das Full-Stack-Nutzerverhalten. Für das TypeScript-Frontend wäre trotzdem Playwright nötig → zwei parallele Test-Stacks mit demselben Gherkin, unlösbarer Stack-Mismatch.
**Verworfen:** Separate Spec-Dokumente + handgeschriebene Tests – erzeugt unvermeidliche Divergenz.

---

### ADR-S041-5: Outside-In ATDD / Double-Loop TDD

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:e2e, testing:gherkin, testing:integration-test

**Entscheidung:** Die Reihenfolge ist immer: Gherkin-Szenario (E2E, rot) → Frontend-Test (rot) → Backend-Integration-Test (rot) → Backend-Code (grün). Das Gherkin-Szenario wird zuerst geschrieben – auch wenn das Frontend noch nicht existiert. Kein Backend-Test darf existieren, ohne dass ein darüberliegender Test ihn fordert.

**Addendum (S083) – nicht-E2E-beobachtbare Anforderungen:** Anforderungen, die auf der E2E-/Nutzerebene **nicht beobachtbar** sind (HTTP-Caching-Header wie ETag, Concurrency-Token, sonstige Transport-/Protokoll-Eigenschaften), werden auf der **obersten Schicht getestet, auf der sie beobachtbar sind** – i.d.R. die Service-Client-/HTTP-Boundary (Frontend via MSW: `If-None-Match` gesendet, 304 verarbeitet) bzw. der Backend-Integrationstest (ETag-Header, 304 bei Match). Ein fehlender Gherkin-/E2E-Treiber ist für solche Querschnitts-Eigenschaften **kein** Outside-In-Verstoß; ein E2E-Test, der rohe HTTP-Mechanik durch den Browser prüft, wäre hier das falsche Werkzeug.

**Testnamen für scenario-lose Querschnitts-Tests:** Da kein `@US-NNN`-Szenario existiert, entfällt das `USxxx_ScenarioType_`-Pflichtpräfix (`docs/process/e2e-testing.md`). Solche Tests tragen stattdessen einen sprechenden, am Concern orientierten Namen (z.B. `ETagMiddleware_IfNoneMatchMatchesETag_Returns304WithoutBody`). Ein erzwungenes `US904`-Präfix auf einer endpoint-agnostischen Middleware wäre semantisch falsch.

---

### ADR-S041-6: E2E Quality Gate: Spec-driven Checklist (nicht Coverage-Metrik)

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:e2e, testing:gherkin

**Entscheidung:** Quality Gate für E2E-Tests = Spec-driven Checklist: Für jede User Story min. 1 Happy-Path-Szenario, für jede Rejection-Regel min. 1 Rejection-Szenario, für jeden Fehlerfall min. 1 Error-Szenario. Verifiziert via `@US-ID`-Tags + CI-Skript.

**Klarstellung Coverage:** 100% Branch/Line-Coverage wird projektübergreifend gehalten. Was abgelehnt wurde: ein *separater* Coverage-Gate exklusiv für E2E-Tests.

**Verworfen:** Separater Branch/Line-Coverage-Gate für E2E-Tests – misst Ausführung statt Korrektheit.

---

### ADR-S041-7: Bidirektionale Traceability: Spec ↔ Test

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:e2e, testing:gherkin

**Entscheidung:** Zwei-Richtungs-Prüfung: (1) Spec → Test: Gate schlägt fehl wenn Spec-Eintrag kein Szenario hat. (2) Test → Spec: CI-Check verifiziert dass jeder `@US-ID`-Tag auf einen gültigen Spec-Eintrag zeigt.

**Addendum (S088) – Link-Mechanismus `// Szenario:`-Kommentar:** Der konkrete Träger der Spec↔Test-Verknüpfung ist ein `// Szenario: <exakter Gherkin-Titel>`-Kommentar direkt über jedem Playwright-Testfall in `Client/e2e/**/*.spec.ts`. Der Titel (statt der Kategorie-Tags wie `@US-904-error`, die nicht pro Szenario eindeutig sind) ist der Schlüssel, weil er pro Szenario eindeutig ist und bereits in der Feature-Datei existiert (kein paralleler ID-Namespace).

Drei Invarianten, durchgesetzt vom **PreToolUse-Hook `check-e2e-scenario-ref.py`** (blockiert den Edit, exit 2, bevor ein Verstoß landet – Poka-Yoke):
- **Präsenz:** jeder Testfall (`test(`/`test.only|skip|fixme(`, nicht `describe`/Hooks) hat einen `// Szenario:`-Kommentar.
- **Gültigkeit:** jeder Kommentar-Titel matcht exakt ein Szenario in `features/`.
- **Eindeutigkeit:** kein Titel doppelt über E2E-Specs hinweg.

Verwertet werden die Kommentare von **`next_run.py`**: DONE-Erkennung (Titel kommt in einer Spec vor) speist `--open`/`--done` und die Auflösung des `{{NEXT_RUN}}`-Platzhalters in `AGENT_MEMORY.md` (Story → Feature-Datei via deren `@US-NNN`-Tag → erster offener Lauf in Datei-Reihenfolge; Priorität kann das via expliziten Anstrich überschreiben). `next_run.py --check` ist der repo-weite Beide-Richtungen-Verifier (fängt auch Feature-Retitle, der einen Kommentar verwaisen lässt). Der Mapping-Check ist bewusst **Orchestrator-Verantwortung** (nur dieser schreibt E2E-Tests) und **nicht** Teil des Subagenten-`qa-check.py`.

**Addendum (S097) – Umbenennung `next_scenario.py` → `next_run.py`:** Mit der Umstellung von `implementing-scenario` auf Szenario-Läufe (ein Lauf = ein oder mehrere Szenarien desselben Clusters, `# @run-N`-Kommentar-Tag, siehe `.claude/skills/gherkin-workshop/references/scenario-clustering.md`) löst das Script nicht mehr das nächste **Einzel**-Szenario auf, sondern den nächsten offenen **Lauf** (Gruppierung über `scenario["run"]["number"]`; Szenarien ohne Run-Tag bleiben rückwärtskompatibel Einzel-Läufe). Name und Platzhalter (`{{NEXT_SCENARIO}}` → `{{NEXT_RUN}}`) folgen dem allgemeineren Konzept, damit kein erneuter Rename fällig wird, wenn weitere Storys geclustert werden.

**Addendum (S169) – Akzeptanztest auf tieferer Ebene:** Ein Szenario hat genau einen Akzeptanztest; Standard ist der E2E-Test. Steht erst fest, dass das Szenario nicht als E2E-Test umsetzbar ist, wird es auf Komponenten- bzw. Integrationsebene getestet, und der Test trägt direkt unter `// Szenario: <Titel>` die Zeile `// Ebene: <Komponente|Integration> – <Grund>`; der Grund kommt aus einer geschlossenen Liste (nicht deterministisch über die Oberfläche herstellbar / bräuchte einen Eingriff, den das Produkt nicht hat / Abwesenheit über Zeit). Die Liste ist kein Kriterium dafür, ob E2E geht – sie wird erst danach herangezogen. Regel und Ablauf: [Testebene eines Szenarios](../process/e2e-testing.md#E2E-testebene). Für die Traceability heißt das: `next_run.py` zählt ein Szenario auch über einen solchen Test als umgesetzt (`implementiert_in`, gemeinsam für Session-Agenda und Tracker-Anker); `check-e2e-scenario-ref.py` schützt auch diese Verweise vor dem Verwaisen und lässt kein Szenario zugleich E2E- und Ebene-Test haben; `check-test-spec-ref.py` prüft die Form der Zeile; `next_run.py --check` prüft den Bestand (Titel vorhanden, Ebene-Zeile je Titel nur einmal, nicht zugleich E2E). **Begründung:** Vorher verlangte die Traceability je Szenario einen E2E-Test. Verhalten, das E2E nicht herstellbar ist (Timing, Serverzustand, Abwesenheit), wurde deshalb nicht als Szenario, sondern als Regel im Feature-Kopf mit Test-Vermerk geführt – ein zweites, ungeprüftes System neben den Szenarien, dessen Vermerke weder auf Form noch auf den entstandenen Test geprüft wurden. **Verworfen:** Die Vermerke maschinell gegen die Tests abgleichen – hält das zweite System am Leben, statt es zu ersetzen; die Ebene schon im Workshop festlegen – dort fehlt die Architektur-Kenntnis, ob E2E geht.

---

### ADR-S103-1: Navigation zwischen Seiten – eigenes Cross-Feature statt Story-Feature

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:gherkin, testing:e2e, frontend:react

**Entscheidung:** Sobald eine Story eine neue Seite/Route einführt und bereits mindestens eine andere Seite existiert, gehört das Szenario "wie kommt der Nutzer dorthin" nicht in das Feature-File der Entität, sondern in eine eigene, entitätsübergreifende Datei `features/navigation.feature`, getaggt mit der neuen Feature-Tag-Klasse `@CROSS-<domain>` (erste Instanz: `@CROSS-navigation`). `@CROSS-*` ergänzt `@NFR-*` (docs/process/e2e-testing.md): beide sind Feature-Tags ohne US-ID mit identischer Traceability-Pflicht, `@NFR-*` für nicht-funktionale, `@CROSS-*` für funktionale Querschnitts-Szenarien.

Die Prüfung "entsteht hier ein Navigations-Bedarf?" wird fester Bestandteil der UI-Verhaltens-Checkliste in Schritt 1 des `gherkin-workshop`-Skills (Aspekt "Erreichbarkeit (Navigation)") – für die erste Seite der Anwendung "Nicht relevant", ab der zweiten Seite relevant.

Zusätzlich strukturelle Vorgabe (Interaction Design, kein Szenario nötig dafür): jede Route bekommt einen Eintrag in der In-App-Navigation, erzwungen per Review – UX-Guideline `coding-guideline-ux.md` Prinzip 9.

**Begründung:** Ohne eigene Datei müsste beim Hinzufügen der zweiten Seite nachträglich ein bereits abgeschlossenes Feature-File (z.B. `ingredients.feature`) angepasst werden, nur weil eine andere Story einen neuen Nav-Weg dorthin braucht – das widerspricht dem Prinzip, dass abgenommene Specs nicht rückwirkend fremde Anforderungen aufnehmen. Eine eigene Story/Epic "Navigation" wurde verworfen (siehe unten), weil Navigation selbst i.d.R. keinen eigenständigen Business-Value hat (INVEST-Kriterium "Valuable" verletzt) und das Risiko eines vorab gebauten Nav-Frameworks ohne konkreten zweiten Bedarf birgt.

**Verworfen:** Eigene User Story/Epic "Navigation" – kein eigenständiger Business-Value, Gefahr von Premature-Abstraction (Nav-Framework vor dem zweiten konkreten Anwendungsfall).

### ADR-S131-1: Der nächste Lauf ergibt sich aus Phase und Abhängigkeitskante, nicht aus der aktuellen Story

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:gherkin, testing:e2e

**Entscheidung:** Jeder Implementierungs-Lauf trägt zwei maschinenlesbare Angaben in der Feature-Datei:

- eine **Phase** (`SKELETON`, `MVP`, `V1`) – als Datei-Direktive `# @phase: <P>` im Feature-Header, für alle Läufe der Datei, oder pro Lauf als `· Phase:<P>` am `# @run-N`-Tag, was den Datei-Default ersetzt;
- optionale **Abhängigkeitskanten** `· braucht:<refs>` bzw. `# @braucht: <refs>` – kommaseparierte Vorgänger-Läufe, `run-8` datei-intern und `US-904/run-8` datei-übergreifend (Präfix = Top-Level-Tag der Zieldatei ohne `@`).

`next_run.py` löst den nächsten Lauf daraufhin über **alle** Feature-Dateien auf: Fällig ist ein Lauf, dessen Phase das Projekt laut `**Phase:**` in `AGENT_MEMORY.md` erreicht hat und dessen Vorgänger vollständig implementiert sind. Vorgänger sind die Ziele seiner Kanten und jeder kleiner nummerierte Lauf derselben Datei aus gleicher oder früherer Phase – die Nummer ist dort die Build-Reihenfolge, eine solche Abhängigkeit steht deshalb nicht als Kante da. Sortierung: aktuelle Story zuerst, dann Phasen-Rang, Feature-Datei, Run-Nummer. `--check` blockt einen Lauf ohne Phase, eine Kante ohne Ziel und jeden Zyklus. Ein Verweis ohne Ziel hält seinen Lauf **zurück** statt durchzulassen – ein Vertipper soll sichtbar bremsen, nicht still passieren.

**Begründung:** Zuvor lief die Auflösung ausschließlich über den `@US-NNN`-Tag der aktuellen Story. Querschnittliche Dateien (`@CROSS-*`, `@NFR-*` nach ADR-S103-1) tragen keinen solchen Tag und wurden deshalb strukturell nie als nächster Lauf vorgelegt – acht geschriebene, freigegebene Szenarien hatten keinen Weg in die Implementierung. Die Phase allein behebt das nicht: Sie hat drei Stufen, innerhalb derer praktisch alles gleichzeitig liegt, und ersetzt zugleich den einzigen Reihenfolge-Schutz, den es gab (die Arbeitsweise „eine Story nach der anderen"). Reihenfolge braucht deshalb eine eigene, explizite Relation. Der `gherkin-workshop` ermittelt sie ohnehin bereits (Schritt „Zustands-Abhängigkeiten auflösen"), warf sie bisher aber weg und kodierte nur ihr Ergebnis in die Run-Nummer – die datei-lokal vergeben wird und über Dateigrenzen hinweg nichts ordnet.

**Verworfen:** Globale, dateiübergreifende Run-Nummern – jede neue Story erzwänge Einschübe (`run-11.5`) oder eine Neunummerierung, die alle `// Szenario:`-Verweise und AGENT_MEMORY-Einträge bräche; zudem erzwingt eine totale Ordnung Reihenfolge auch dort, wo keine besteht. Ebenfalls verworfen: Phase nur an den beiden querschnittlichen Dateien statt an allen Läufen – die Scope-Angabe lag dort bereits als Prosa-Kommentar vor (`# Implementierungs-Scope: MVP`) und war zum Zeitpunkt dieser Entscheidung schon inkonsistent zu `architecture.md`, was genau der Drift ist, den ein maschinell gelesener Anker verhindert.

### ADR-S150-2: Backend liefert die SPA aus – Fallback auf `index.html` außer unter `/api/`

**Status:** Accepted
**Tags:** scope:cross-cutting, tooling:build, http:404

**Entscheidung:** Das Backend liefert den Client-Build aus `Server/wwwroot/` (Vite-`outDir`) als statische Dateien aus. Jeder Pfad, für den es weder einen Endpoint noch eine Datei gibt, bekommt `index.html` – die Adresse wertet dann das Client-Routing aus (Startseite, Direktlinks auf Rezepte, „Seite nicht gefunden."). Ausgenommen sind Pfade unter `/api/`: Ein unbekannter API-Pfad bleibt eine 404 ohne HTML-Body.

Genauer:
- **Nur Pfade ohne Dateiendung** im letzten Segment bekommen `index.html`. Eine fehlende Datei (`/assets/fehlt.js`, `/favicon.ico`) bleibt 404 – sonst bekäme ein Browser mit veraltetem Asset-Verweis HTML statt Skript.
- **Nur Lese-Anfragen** (GET, HEAD) bekommen `index.html`; ein `POST` auf einen Client-Pfad bekommt 405 ohne Body – der Pfad ist eine Leseadresse, kein HTML.
- **Unter `/api/` antwortet das Routing selbst:** Unbekannter Pfad 404, bekannter Pfad mit falscher Methode 405 – der Fallback darf die 405 nicht überdecken. Groß-/Kleinschreibung spielt dabei keine Rolle (`/API/…` wie `/api/…`).
- **Das API-Präfix hat im Server eine einzige Quelle.** Die Ausnahme ist nur korrekt, solange jeder Endpoint darunter liegt.
- **Die Auslieferung setzt einen Client-Build in `Server/wwwroot/` voraus.** In der Entwicklung und im E2E-Lauf liefert stattdessen der Vite-Dev-Server den Client und leitet `/api` weiter (`Client/playwright.config.ts`: `baseURL` auf den Vite-Port); die Auslieferung durch das Backend sichern die Integrationstests in `Server.Tests/SpaHostingTests.cs`.

**Begründung:** `docs/reference/architecture.md` (Deployment) sieht genau diese Auslieferung vor, `Server/Program.cs` setzte sie nicht um – ohne Vite-Dev-Server lud damit weder `/` noch ein Direktlink die Anwendung (Befund im Review von CROSS-navigation run-3). Direktlinks auf Rezepte sind entschieden (ADR-S135-5) und brauchen den Fallback, weil der Server die Client-Routen nicht kennt. Die Ausnahme für `/api/` verhindert, dass ein Aufrufer der API auf einem Tippfehler 200 mit einer HTML-Seite statt 404 bekommt – der Frontend-Service-Client läse sie als kaputtes JSON statt als „nicht gefunden".

**Verworfen:**
- **Eigener Static-Server (z.B. nginx-Container) vor dem Backend** – zweiter Dienst im Deployment, widerspricht der Festlegung in `architecture.md`, ohne dass ein Bedarf (Lastverteilung, CDN) besteht.
- **Hash-Routing (`/#/recipes/…`)** – bräuchte keinen Fallback, macht aber Direktlinks und Lesezeichen unlesbar und widerspricht den Adressen der Szenarien.

### ADR-S151-1: Data-Router von React Router, Daten weiter über TanStack Query

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react

**Entscheidung:** Der Client nutzt React Router im Data-Modus: Die Routentabelle wird mit `createBrowserRouter` gebaut und über `<RouterProvider>` gerendert; Tests bauen dieselbe Tabelle mit `createMemoryRouter`. Von den Funktionen des Data-Modus wird genutzt, was ein Szenario braucht – zuerst `useBlocker` für die Nachfrage beim Verlassen des Rezeptformulars (ADR-S135-6). Laden und Speichern laufen weiter über TanStack Query und die Service-Schicht (ADR-S056-1), nicht über `loader`/`action` des Routers.

**Begründung:** Navigation abfangen – Navigationsleiste wie Browser-Zurück, mit Rückkehr ins Formular unter derselben Adresse – bietet React Router nur über `useBlocker`, und den gibt es im deklarativen Modus (`<BrowserRouter>`) nicht (React-Router-Doku „Picking a Mode"; im Code: `useBlocker` verlangt den Data-Router-Kontext). Der deklarative Modus war mit der ersten Route ohne dokumentierte Abwägung gekommen. Die Datenfunktionen des Routers bleiben ungenutzt, weil die Datenschicht samt Fehlerkategorien und Conditional Requests (ADR-S054-1, ADR-S084-3) schon über TanStack Query steht; zwei Ladewege wären ein Bruch ohne Nutzen.

**Verworfen:**
- **Deklarativer Router mit eigenem Abfangen** – Klicks über einen eigenen Wächter, Browser-Zurück über einen Platzhalter-Eintrag im Verlauf: baut einen Teil des Routers nach und verfälscht den Verlauf, den ADR-S135-6 festlegt.
- **Framework-Modus** – Vite-Plugin und dateibasierte Routen; ein Umbau ohne Bedarf (kein Server-Rendering, kein Code-Splitting gefordert).

---

## API-Validierung & Fehlerbehandlung (alle Endpoints)

### ADR-S000-1: Collect-all Validation: kein Fail-Fast für unabhängige Felder

**Status:** Superseded by ADR-S090-1 (Body-Form `string[]` → feld-keyed; collect-all-Prinzip bleibt gültig)
**Tags:** scope:cross-cutting, arch:validation, http:422

**Entscheidung:** Alle unabhängigen Felder werden vollständig validiert; alle Fehler werden gesammelt zurückgegeben (`422`, Body: `string[]`). Abhängige Validierungen (z.B. `unit` nur prüfen wenn `quantity` gesetzt) bleiben kurzschließend.

**Begründung:** Nutzer sollen alle ihre Fehler auf einmal sehen, nicht einen nach dem anderen.

**Hinweis (S090):** Das collect-all-Prinzip (alle unabhängigen Felder validieren, Fehler sammeln, abhängige Validierungen kurzschließend) bleibt unverändert gültig. Nur die **Body-Form** wurde von flachem `string[]` auf feld-keyed umgestellt – siehe ADR-S090-1.

---

### ADR-S090-1: 422-Fehler-Contract ist feld-keyed (RFC 9457), nicht flaches string[]

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:validation, http:422

**Entscheidung:** Der 422-Validierungsfehler-Body ist **feld-keyed** im Stil von RFC 9457 / ASP.NET `ValidationProblemDetails`: ein `errors`-Objekt, das jeden Feldnamen (= JSON-Property-Name des Requests, z.B. `name`, `baseUnit`) auf seine Fehlermeldungen (`string[]`) abbildet.

```json
{ "status": 422, "errors": { "name": ["Name darf nicht leer sein."] } }
```

Das Frontend konsumiert ausschließlich `errors` und ordnet jede Meldung ihrem Feld zu (Feld markieren + Helper-Text). Weitere Envelope-Felder (`type`/`title`/`status` aus ProblemDetails) sind erlaubt, aber kein Vertragsbestandteil. Die konkrete ASP.NET-Mechanik (`Results.ValidationProblem(errors, statusCode: 422)` o.ä.) wählt der Implementer unter TDD.

**Begründung:**
1. **Feld-Zuordnung ohne String-Matching:** Ein flaches `string[]` zwingt das Frontend, Meldungen per Textvergleich Feldern zuzuordnen – fragil und an die exakten deutschen Texte (ADR-S051-2) gekoppelt. Feld-Keys lösen das strukturell.
2. **Single Source of Truth bleibt server-seitig:** Reine Display-Information wandert ins Frontend, die Validierungs**logik** und die Texte bleiben einzig im Backend → kein Drift (Mutation Score schützt nachweislich *nicht* gegen Cross-Stack-Drift; nur ein Full-Stack-E2E am Grenzwert oder eine einzige Quelle tut das).
3. **Forward-kompatibel mit OpenAPI:** Feld-keyed ProblemDetails *ist* der RFC-9457-/ASP.NET-Standard; eine spätere OpenAPI-/Codegen-Migration baut darauf auf statt sie zu ersetzen.

**Geltungsbereich Feldnamen:** Keys = Request-JSON-Property-Namen. Collection-/Cross-Field-Fehler (z.B. Recipe `ingredients`/`steps` leer) keyen auf den jeweiligen Feldnamen; ein eventueller globaler Key wird festgelegt, sobald ein solcher Endpoint implementiert wird (derzeit nur Ingredients implementiert).

**Validierung bleibt server-only / Client-Validierung aufgeschoben:** Die Validierungslogik liegt ausschließlich im Backend; das Frontend zeigt die 422-Antwort. Client-seitige Validierungs*logik* (Submit-Blockieren, Instant-Feedback) ist **aufgeschoben aus YAGNI** – *nicht* weil Drift unlösbar wäre, sondern weil sich der Aufwand für den realistischen Bedarf derzeit nicht lohnt. Die maßgebliche Argumentkette (gilt auch für ein künftiges Wiederaufgreifen – diese Abwägung kam schon mehrfach auf, daher hier **front-loaded** festgehalten, damit sie nicht erneut von vorn aufgerollt wird):

1. **Nur Required braucht realistisch Client-Validierung.** maxLength ist abuse-only (valide Nutzer treffen das Limit nie → Instant-„zu lang" wertarm); Range/Regex werden in dieser trivialen Domäne selten falsch eingegeben. Der UX-Gewinn konzentriert sich auf „Pflichtfeld leer".
2. **Drift ist lösbar, nicht unmöglich.** Drift-frei wäre *backend-getriebene* Constraint-Metadaten: ein Constraints-Endpoint, der per Reflection aus den Domänen-Typen ableitet (z.B. Property-Typ `NonEmptyTrimmedString` ⇒ Pflicht-String) → generischer Client-Validator. Setzt voraus, dass Constraints als **reflektierbare Metadaten** am Domänen-Typ liegen (heute teils imperativ → Refactor nötig). OpenAPI-Codegen ist im harten Teil ~äquivalent (DTOs ≠ Domänen-Objekte; die Ableitung ist die eigentliche Arbeit). Native HTML-`required`/`maxLength` ist *nicht* der Weg (siehe Verworfen).
3. **Fokus-aufs-erste-Fehlerfeld bleibt ohnehin custom.** Uniqueness (Duplikat-Name) ist inhärent server-only → 422; Client-Validierung ersetzt das nicht. Die Affordance-/Fokus-Baseline (UX-Guideline Prinzip 8) ist also unabhängig von dieser Frage nötig.
4. **Cross-Stack-Contract-Test schützt nur mit geteilter Fixture**, die beide Stacks konsumieren (zwei separate Asserts pro Stack = wieder Drift); alternativ Pact.

Pflichtfeld-**Markierung** (Affordance, keine Logik) ist davon unberührt und per eigenem Szenario abgedeckt (UX-Guideline Prinzip 8).

**Cross-Stack-Drift-Strategie (konkreter Trigger):** Der 422-Body-Shape ist zwischen BE (`Results.ValidationProblem`) und FE (`FieldErrorBody`) nicht durch eine einzige Quelle abgesichert, sondern **behavioral pro Feld** über Full-Stack-E2E der geübten Fehlerfelder (Shape-Drift bricht das E2E). Das genügt, solange der Body nur **Display-Text** trägt – das FE rendert, verzweigt aber keine Logik auf der Struktur. Eine **einzige Quelle** (OpenAPI-Codegen; bewusst als YAGNI aufgeschoben, weil die Schnittstelle klein und feld-keyed-forward-kompatibel ist) wird eingeführt, **sobald das Frontend den 422-Body über reines Anzeigen hinaus für Logik konsumiert** (auf Body-Struktur/Codes verzweigt statt nur Text zu rendern). Der derzeitige ungeprüfte `as`-Cast in `createIngredient` ist bis dahin kosmetisch.

**Verworfen:**
- **Flaches `string[]`** (ADR-S000-1) – keine Feld-Zuordnung, Frontend müsste auf exakte Texte matchen.
- **Client-seitige Validierungslogik als hand-duplizierte zweite Quelle** (native HTML-`required`/`maxLength` o.ä.) – dupliziert Regeln → Drift-Fläche, und Browser-Default-Meldungen kollidieren mit unseren Texten (ADR-S051-2). Drift-*frei* wäre nur backend-getriebene Constraint-Metadaten (→ Aufschub-Begründung oben, Punkt 2) → als YAGNI aufgeschoben.
- **Shared Validation Schema (Zod/JSON-Schema über beide Seiten)** – scheitert am C#/TS-Sprachbruch (kein gemeinsamer Runtime).

---

### ADR-S051-1: Strings trimmen vor Validierung, getrimmten Wert speichern

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:validation

**Entscheidung:** Alle String-Felder werden im Request-Handler vor der Validierung getrimmt. Gespeichert wird der getrimmte Wert. Ein String der nach Trimming leer ist, verletzt die Nicht-Leer-Constraint.

**Addendum (S135):** Das Trimmen ist Teil der vollständigen Text-Normalisierung nach ADR-S135-1; „getrimmt" heißt seither „normalisiert".

---

### ADR-S135-1: Texteingaben werden einheitlich normalisiert – vor Prüfung und Speicherung

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:validation, arch:domain-type

**Entscheidung:** Jedes Textfeld (Zutat: Name, Basiseinheit; Rezept: Titel, Schritt-Anweisung, jede Zutatenzeile; jedes künftige) wird vor Prüfung und Speicherung normalisiert:
1. Jede Folge von Leerraum – jedes Unicode-Leerzeichen einschließlich geschützter Leerzeichen, Tabulator, Zeilenumbruch – wird zu einem Leerzeichen. Leerraum ist genau die Unicode-Eigenschaft `White_Space` (wie `\p{White_Space}` im Client), **nicht** .NET `char.IsWhiteSpace` – das zählt zusätzlich U+001C–U+001F, und Client und Server entschieden dann verschieden.
2. Unsichtbare Zeichen werden entfernt: Leerzeichen ohne Breite (U+200B), weiches Trennzeichen (U+00AD), Wortverbinder (U+2060), Byte-Order-Mark (U+FEFF).
3. Der Text wird in die Unicode-Normalform NFC gebracht und getrimmt.

Längengrenzen, Leer-Prüfung, Eindeutigkeit und die in Meldungen zitierten Werte beziehen sich auf den normalisierten Wert. Ein „Zeichen" ist eine UTF-16-Codeeinheit – wie in der bestehenden Längenprüfung und bei `maxlength` im Browser (ein Emoji zählt meist 2). Garantiert wird die Regel über einen geteilten Texttyp (ADR-S112-5), nicht je Feld. Entscheidet der Client selbst über einen Text (z. B. ob ein Schrittfeld leer ist und mitgeschickt wird, ob es Eingaben für die Nachfrage „Eingaben verwerfen?" gibt), normalisiert er gleich wie der Server. Spezifikation: `features/text-input.feature` (`@CROSS-text`).

**Begründung:** Text wird beim Erfassen von Rezepten typischerweise aus Webseiten kopiert und bringt geschützte Leerzeichen, zerlegte Umlaute oder unsichtbare Trennzeichen mit. Ohne Normalisierung entstehen Werte, die gleich aussehen, aber verschieden sind: Die Eindeutigkeit von Namen und Titeln (ADR-S105-2) griffe nicht, und eine Zutatenzeile fände die Zutat nicht. Mehrfacher Leerraum im Inneren hat in keinem Feld eine Bedeutung.

**Konsequenz:** Verhaltensänderung für US-904 (Zutaten): Name und Basiseinheit werden normalisiert, die Eindeutigkeit gilt für den normalisierten Wert. Bestehende Daten werden nicht migriert (SKELETON: Drop+Recreate).

**Verworfen:**
- **Nur trimmen (ADR-S051-1 allein)** – lässt die kopierten Sonderzeichen durch, s. Begründung.
- **Unicode-Normalform NFKC** – faltet auch Zeichen mit eigener Bedeutung (z. B. „½" zu „1⁄2", hochgestellte Ziffern); NFC vereinheitlicht nur die Darstellung desselben Zeichens.
- **Graphem-Cluster als Zähleinheit** – wiche von `maxlength` im Browser und der bestehenden Prüfung ab; Felder mit Emoji sind in dieser Domäne selten.

---

### ADR-S051-2: 422-Fehlermeldungstexte (Deutsch, spezifisch, unveränderlich)

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:validation, http:422

**Entscheidung:** Die deutschen Fehlermeldungstexte sind feste Werte – Änderungen sind Breaking Changes (E2E-Tests schlagen fehl).

| Feld / Kontext | Text |
|----------------|------|
| `name` leer (Ingredient) | `"Name darf nicht leer sein."` |
| `name` zu lang (Ingredient, > 30 Zeichen) | `"Name darf maximal 30 Zeichen lang sein."` |
| `name` bereits vergeben (aktives Duplikat, ADR-S004-1) | `"Eine Zutat mit dem Namen '{name}' existiert bereits."` (`{name}` = getrimmter Request-Wert, nicht der gespeicherte) |
| `baseUnit` leer | `"Einheit darf nicht leer sein."` |
| `baseUnit` zu lang (> 20 Zeichen) | `"Einheit darf maximal 20 Zeichen lang sein."` |
| `title` leer (Recipe) | `"Titel darf nicht leer sein."` |
| `ingredients` leer | `"Rezept muss mindestens eine Zutat haben."` |
| `steps` leer | `"Rezept muss mindestens einen Schritt haben."` |
| `sourceUrl` nicht absolut | `"Quell-URL muss eine absolute URI sein."` |
| `quantity` ≤ 0 | `"Menge muss größer als 0 sein."` |
| `unit` leer bei gesetzter `quantity` | `"Einheit darf nicht leer sein."` |
| `instruction` leer | `"Schritt-Anweisung darf nicht leer sein."` |
| `ingredientId` nicht gefunden/soft-deleted | `"Eine oder mehrere Zutaten wurden nicht gefunden."` |

**Addendum (S111) – Zeile „Restore: bereits aktiv" gestrichen:** Die Tabelle führte für den Restore-Fall „bereits aktiv" den festen Text `"Zutat ist bereits aktiv."`. Die Zeile stammt aus S051, wurde nie implementiert und ist mit ADR-S111-1/-3 überholt – analog zur „plain text"-Klausel in ADR-S004-1, die Addendum S105 ersetzt hat. Zwei Gründe: (1) Der Fall ist kein 422-Feldfehler, sondern ein `409` mit strukturiertem Body, den der Client **logisch verarbeitet** – genau die Konsum-Art, die ADR-S090-1s Display-only-Strategie ausnimmt. (2) Ein fixer Text erklärt dem Nutzer nicht, *warum* seine Eingabe nicht gilt; die Meldung muss den gespeicherten Stand benennen und wird deshalb im Frontend aus dem 409-Body gebildet (Wortlaut in ADR-S111-3). Der Fall tritt zudem nur noch bei **abweichenden** Werten auf – bei identischen Werten gibt es keinen Fehler mehr (ADR-S111-1).

**Addendum (S135) – Rezept anlegen (US-602):** Neue feste Texte. `{…}` sind die eingegebenen, normalisierten Werte (ADR-S135-1); `{basiseinheit}` ist die gespeicherte Basiseinheit der Zutat.

| Feld / Kontext | Text |
|----------------|------|
| `title` zu lang (> 100 Zeichen) | `"Titel darf maximal 100 Zeichen lang sein."` |
| `title` bereits vergeben | `"Ein Rezept mit dem Titel '{titel}' existiert bereits."` |
| `instruction` zu lang (> 1000 Zeichen) | `"Schritt-Anweisung darf maximal 1000 Zeichen lang sein."` |
| Zutatenzeile: Menge keine Zahl | `"„{zeile}“: Menge muss eine Zahl sein (z. B. 1,5)."` |
| Zutatenzeile: Menge ≤ 0 | `"„{zeile}“: Menge muss größer als 0 sein."` |
| Zutatenzeile: mehr als 3 Nachkommastellen | `"„{zeile}“: Menge darf maximal 3 Nachkommastellen haben."` |
| Zutatenzeile: Menge > 9999,999 | `"„{zeile}“: Menge darf maximal 9999,999 sein."` |
| Zutatenzeile: Zutat unbekannt oder gelöscht | `"„{zeile}“: Zutat '{name}' nicht gefunden. Neue Zutaten werden auf der Zutaten-Seite angelegt."` |
| Zutatenzeile: Einheit ≠ Basiseinheit | `"„{zeile}“: Einheit '{einheit}' passt nicht zu '{name}' (möglich: '{basiseinheit}')."` |
| Zutatenzeile: Menge ohne Einheit | `"„{zeile}“: Einheit fehlt (für '{name}': '{basiseinheit}')."` |
| Zutatenzeile: Zutat doppelt | `"„{zeile}“: Zutat '{name}' steht bereits in einer früheren Zeile."` |

Die Zeilen `unit` leer bei gesetzter `quantity` und `ingredientId` nicht gefunden gelten nicht für Rezepte aus Zutatenzeilen: Dort ersetzen sie „Einheit fehlt …" und „Zutat '…' nicht gefunden …", die die Zeile zitieren und den Ausweg nennen. Das Zitat steht vorn, weil ein Textfeld keine Zeilennummern zeigt. Grammatik der Zeile und Reihenfolge der Mengenprüfungen: ADR-S135-2.

**Addendum (S148) – Zeile nur aus einer Menge:** `"„{zeile}“: Zutat fehlt."` – für eine Zeile, in der nach der Menge kein Wort mehr steht (ADR-S135-2, Addendum S148).

---

### ADR-S112-1: Fehlerantworten sind umgebungsunabhängig – `UseExceptionHandler` wird unbedingt registriert

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:error-handling, http:500, testing:integration

**Kontext/Problem:** ASP.NET registriert die Developer Exception Page automatisch als **erste** Middleware, sobald `ASPNETCORE_ENVIRONMENT=Development` ist (MS-Doku „ASP.NET Core middleware": „The project templates automatically register this middleware as the first middleware in the pipeline when the environment is `Development`"). Ohne eigenen Handler ist der Fehlerpfad damit umgebungsabhängig: Development liefert Stack-Trace und Quellcode-Ausschnitte im Body, jede andere Umgebung einen 500 **ohne** Body (Kestrel). Das ist doppelt unangenehm. (1) Die E2E-Suite läuft als Umgebung `E2E` und übt damit nie den Pfad aus, der in Produktion liefe – umgebungsabhängiges Verhalten ist per Konstruktion nicht E2E-testbar. (2) Ein Deployment mit versehentlich gesetztem `Development` leakt technische Details.

**Entscheidung:** `UseExceptionHandler` wird in `Server/Program.cs` **unbedingt** registriert – ausdrücklich nicht in einem `if (!IsDevelopment())`. Er mappt unbehandelte Exceptions generisch auf RFC-7807-ProblemDetails ohne technische Details und **loggt** den Stack-Trace serverseitig. Im Fehlerpfad existiert damit kein Umgebungs-Zweig mehr.

**Begründung:** Der explizit registrierte Handler liegt **innerhalb** der Developer Exception Page (die als erste Middleware außen sitzt) und fängt die Exception daher zuerst – nach außen propagiert nichts mehr, die Dev-Seite kommt nie zum Zug. Ein Verhalten ohne Umgebungs-Zweig ist in *jeder* Umgebung dasselbe; damit übt E2E denselben Pfad aus wie Produktion, und die Umgebungs-Divergenz **verschwindet, statt getestet werden zu müssen**. Der Stack-Trace geht nicht verloren, er wandert ins Log – so von `docs/process/nfr.md` (Sektion Security) gefordert.

**Verworfen:**
- **Handler nur außerhalb Development** (`if (!IsDevelopment())`) – erhält genau den Umgebungs-Zweig, der das Problem ist, und lässt den Leak-Pfad bestehen.
- **Nur dokumentieren, dass Development nicht deployt wird** – Konvention statt Konstruktion; verlässt sich auf Disziplin.

**Kosten:** Lokal keine Developer Exception Page im Browser; der Stack-Trace steht im Server-Log. Bewusst akzeptiert – einheitliches, testbares Verhalten wiegt schwerer als der Debug-Komfort.

**Grenze / offen:** Das „Log", in das der Stack-Trace wandern soll, **existiert als gestaltete Senke noch nicht**: `appsettings.json` hat keine `Logging`-Sektion, im Backend gibt es keine `ILogger`-Nutzung, und `nfr.md` kennt keine Observability-Anforderung. Vorhanden ist allein der Framework-Default (Console-/Debug-Provider) – flüchtig, unkonfiguriert. Ein Logging-/Observability-Konzept ist Voraussetzung dafür, dass diese Entscheidung ihren Zweck erfüllt, und muss vor der Umsetzung geklärt sein. – Die Reihenfolge-Semantik (expliziter Handler schlägt Developer Page) ist aus der MS-Doku **abgeleitet, nicht empirisch geprüft** – beim Umsetzen mit einem Integrationstest verifizieren. Der Test soll die Zusicherung über **alle** registrierten Umgebungen fahren (`WebApplicationFactory.UseEnvironment(...)`, Umgebungsliste aus ADR-S112-2); er ist dabei kein Vollständigkeitsbeweis, sondern Regressionswächter gegen ein später eingeführtes `if (IsDevelopment())`. Umsetzung ab MVP, weil der tragende Security-NFR ab MVP gilt.

### ADR-S154-1: Wertebereiche aus dem Anwendungszweck – auch für berechnete Werte und Sammlungen

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:validation, arch:domain-type, db:constraint

**Entscheidung:** Jeder Zahlwert und jede Sammlung bekommt einen Wertebereich, der aus dem Anwendungszweck folgt – eingegebene Werte ebenso wie berechnete (eine Summe, eine Anzahl, ein Datum). Vorgehen:
1. Realistische Grenzen für den Zweck ermitteln: ein Haushalt ambitionierter Hobbyköche, keine Großküche oder Bäckerei (etwa „eine Einkaufsliste reicht höchstens vier Wochen“, „größte Menge einer Zutat auf der Einkaufsliste ~10 kg“). **Der User bestätigt sie** – es ist seine Anwendung, und seine Grenzen können von einer Schätzung abweichen.
2. Die DB-Spalte bekommt die erste Größe, die diese Grenze für den jeweiligen Zweck abdeckt. Ausmultiplizierte Obergrenzen (Höchstzahl × Höchstwert) sind kein Maßstab – sie sind unrealistisch.
3. Der Domänentyp setzt die Grenze durch. Bei einer Eingabe bekommt der Nutzer eine Meldung. Bei einem berechneten Wert ist eine Verletzung ein Logikfehler (etwa doppelt gezählt): Der Vorgang scheitert und wird protokolliert, statt einen unplausiblen Wert anzuzeigen.
4. Die Überlegungen zu jeder Grenze stehen in der ADR des Features, damit sie später nachvollziehbar sind.

**Begründung:** Ein Wert außerhalb des realistischen Bereichs ist fast sicher ein Fehler – bei einer Eingabe ein Tippfehler, bei einem berechneten Wert ein Fehler der Anwendungslogik. „1 t Mehl“ auf der Einkaufsliste ist falsch, auch wenn jede einzelne Rezeptmenge gültig war. Eine Grenze fängt beides ab; ohne sie erscheint der Fehler still als plausibel aussehende Zahl.

**Verworfen:**
- **Keine Grenze für berechnete Werte** (Invariante „durch die Herkunft begrenzt“) – fängt keine Logikfehler.
- **Grenzen aus der Spaltengröße oder ausmultipliziert ableiten** – folgt der Technik statt dem Zweck und liegt weit über jedem realistischen Wert.

---

## Ingredients-Endpoints

### ADR-S004-1: POST /api/ingredients – 409 bei soft-deleted: strukturiertes Objekt + Client-Orchestrierung

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:post, http:409, arch:error-handling

**Entscheidung:** `POST /api/ingredients` mit einem Namen, der bereits soft-deleted existiert, gibt `409 Conflict` zurück mit Body `{ "code": "ingredient_soft_deleted", "id": Guid }`. Aktiver Duplikat-Name (nicht soft-deleted) liefert `422 Unprocessable Content` als field-keyed Body auf `name` (ADR-S090-1): `{ "errors": { "name": ["Eine Zutat mit dem Namen '{name}' existiert bereits."] } }`.

Der Client erkennt den Code und ruft automatisch den Restore-Endpoint auf (transparent für den Nutzer).

**`{name}` in Duplikat-Fehlermeldung = Request-Wert (getrimmt):** Der interpolierte Name ist der Wert wie er im Request gesendet wurde (nach Trimming) – nicht der gespeicherte aktive Name. Beispiel: Request sendet `"tomaten"`, gespeicherter Wert ist `"Tomaten"` → Fehlermeldung: `"Eine Zutat mit dem Namen 'tomaten' existiert bereits."` Standard für Validierungsfehler: Fehler referenzieren die Eingabe, nicht den DB-Zustand.

**Begründung:** Das strukturierte Objekt ermöglicht dem Frontend, den `id`-Wert auszulesen und einen "Wiederherstellen"-CTA anzubieten, ohne Text parsen zu müssen.

**Addendum (S105) – Aktiver Duplikat: 422 field-keyed statt plain text (Konflikt-Auflösung mit ADR-S090-1):** Die ursprüngliche „plain text"-Klausel für den *aktiven* Duplikat-Fall stammt aus der Zeit vor dem field-keyed-422-Contract (ADR-S090-1) und wurde nie implementiert. Sie wird ersetzt: aktives Duplikat läuft über denselben field-keyed 422-Pfad wie alle anderen Feld-Validierungsfehler (`name`-Key, dynamische Meldung) → das Frontend rendert die Meldung ohne Sonderbehandlung am Name-Feld (generischer `FieldErrors`-Konsum in `createIngredient`). **Unberührt bleibt** der soft-deleted-Fall: `409 Conflict` + strukturierter `{ code, id }`-Body – dort verzweigt der Client Logik (Restore-Orchestrierung), was ADR-S090-1s Display-only-422 bewusst *nicht* abdeckt (dessen Drift-Strategie nimmt Body-Logik-Konsum explizit aus). Die beiden Duplikat-Zweige liefern damit unterschiedliche Codes (aktiv 422 / soft-deleted 409), gerechtfertigt durch unterschiedliches Client-Verhalten (anzeigen vs. orchestrieren).

**Durchsetzungs-Mechanismus (S105, s. ADR-S105-2):** Die aktive-Duplikat-Prüfung ist ein **DB-Constraint** (funktionaler Unique-Index auf `LOWER(name)`), kein App-Layer-`AnyAsync`-Check. Der POST fängt die `DbUpdateException` (Postgres `23505`) und mappt sie auf dasselbe field-keyed 422. Das eliminiert das TOCTOU-Fenster eines Check-then-Insert. Der 422-*Contract* oben bleibt unverändert – nur der Mechanismus.

**Verworfen:** Transparentes Server-seitiges Reaktivieren – bricht POST-Semantik, zwei Pfade in einem Endpoint.
**Verworfen:** Immer 409 ohne Restore-Möglichkeit – Sackgasse für den Nutzer.
**Verworfen:** Neu anlegen neben soft-deletem Eintrag – erzeugt stille Inkonsistenz (zwei "Butter"-Einträge mit verschiedenen IDs).
**Verworfen (S105):** App-Layer-`AnyAsync`-Check als alleinige Durchsetzung – TOCTOU-Race unter Nebenläufigkeit (zwei parallele POSTs passieren beide die Prüfung → Duplikat), nicht durch einen Test absicherbar. Ersetzt durch den DB-Constraint (ADR-S105-2).

---

### ADR-S105-1: Integrationstest-Provider: EF-InMemory → Testcontainers-Postgres

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:integration-test, tooling:build

**Entscheidung:** Die `Server.Tests`-Integrationstests laufen gegen ein **echtes Postgres in einem Testcontainer** (`Testcontainers.PostgreSql`) statt gegen den EF-Core-InMemory-Provider. Eine geteilte Fixture je Test-Lauf (xUnit-Collection-Fixture), Schema via `MigrateAsync` (dieselben Migrations wie E2E/Prod), Daten-Reset pro Test. Lebensdauer von Container und Datenbank: ADR-S137-2.

**Begründung:** Der InMemory-Provider ist keine relationale DB – er erzwingt **weder Unique-Constraints noch funktionale Indizes** (`LOWER(name)`). Integritätsregeln wie die case-insensitive Namens-Eindeutigkeit (ADR-S105-2) sind dort strukturell nicht testbar; ein DB-Constraint wäre unverifiziert. Testcontainers nutzt die **identische Engine wie Prod** → kein Dialekt-Drift, alle Constraints/Indizes/Collations greifen im Test exakt wie in Produktion. Deckt sich mit der offiziellen EF-Core-Testing-Guidance (InMemory nicht für Verhalten, das relationale Semantik braucht).

**Konsequenz/Trade-off:** Docker-Abhängigkeit für den Test-Lauf; langsamer als InMemory, insbesondere unter Stryker (Test-Suite pro Mutant) – gemildert durch Container-Wiederverwendung + schnellen per-Test-Reset.

**Verworfen:**
- **EF-InMemory beibehalten** – kann den DB-Constraint nicht durchsetzen → die Kernregel dieses Runs bliebe untestbar, der `DbUpdateException`→422-Zweig ein untestbarer Survivor.
- **SQLite in-memory** – schneller/kein Docker, aber anderer Dialekt und **ASCII-only `LOWER()`** (Umlaute wie „Ä"/„ä" folden nicht) → Umlaut-Case-Insensitivität nicht prod-treu.

**Addendum (S105) – DB-Locale muss umlaut-faltend sein (`en_US.utf8`, nicht `C`):** Ob `LOWER('Ö')='ö'` gilt, hängt am **`LC_CTYPE` der DB**, nicht am Postgres-Dialekt oder Encoding an sich (unter `--locale=C` faltet `LOWER()` nur ASCII, auch bei UTF8-Encoding). Der funktionale `LOWER(name)`-Unique-Index (ADR-S105-2) setzt die Umlaut-Case-Insensitivität (ADR-S051-3) also nur unter einem umlaut-faltenden Locale korrekt durch. Empirisch bestätigt: Der Testcontainer (`postgres:15-alpine`) nutzt Default `en_US.utf8` und faltet Umlaute. `docker-compose.yml` erzwang zunächst `--locale=C` (Test≠Prod-Divergenz) → der Override wurde entfernt, damit initdb denselben Default `en_US.utf8` erbt. Guard: Der case-insensitive Duplikat-Test verwendet bewusst „Öl"/„öl" (nicht ASCII) – auf E2E-Ebene der **einzige** Test, der eine regressierte compose-Locale fängt (Server.Tests nutzt immer den Container-Default). Verworfen: `--locale=en_US.utf8` explizit setzen (Risiko, dass ein künftiges Alpine-Image die Locale nicht generieren kann; der Image-Default ist beweisbar vorhanden).

**Addendum (S105) – Trade-off geteilte Collection (Inter-Klassen-Parallelität):** Ein *einziger* geteilter Container für die ganze Assembly (via `[CollectionDefinition]`) bindet alle Testklassen in **eine** xUnit-Collection → sie laufen **seriell**, nicht klassen-parallel. Bewusst akzeptiert (Container-Start dominiert; ein Container pro Klasse wäre teurer). Die Suite ist gegenüber EF-InMemory rund **4,6× langsamer** (gemessen S105) – spürbar, aber nicht kritisch. Skalierungsrisiko v. a. unter Stryker (Suite pro Mutant) → falls die Suite-Dauer kritisch wird, hier ansetzen: mehrere Collections, je eine Datenbank aus der Vorlage (ADR-S137-2) statt eines Container-Pools. Die Kosten je Lauf trägt nicht mehr der Container-Start (ADR-S137-2).

---

### ADR-S105-2: Eindeutigkeit DB-seitig durchsetzen (DB-only), nicht per App-Layer-Check-then-Insert

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:validation, db:constraint

**Entscheidung (allgemeines Prinzip):** Eindeutigkeitsregeln werden per **Unique-Index in der Datenbank** durchgesetzt, nicht per vorgelagertem App-Layer-`AnyAsync`-Check-then-Insert. Der schreibende Endpoint fängt die `DbUpdateException` (Postgres SqlState `23505`) beim `SaveChangesAsync` und mappt sie auf das field-keyed 422 (ADR-S090-1); der Key ist das/die verletzende(n) Request-Feld(er). Funktionale/partielle/case-insensitive Indizes werden als **Raw-SQL in der Migration** angelegt (nicht per Model-Config ausdrückbar; als Migration vom Mutation-Testing ausgenommen).

**Begründung:** Single source of truth = die DB. Ein App-Layer-Check + separater Insert ist ein **TOCTOU-Race** (zwei parallele Requests passieren beide die Prüfung, bevor der jeweils andere committet), das ohne DB-Constraint weder schließbar noch testbar ist. DB-only eliminiert das Race; da **jeder** Verstoß den Constraint auslöst, ist der 422-Pfad durch die regulären Szenario-Tests deterministisch abgedeckt – kein nur-im-Race-erreichbarer Branch, keine Coverage-Suppression. Voraussetzung ist ein constraint-durchsetzender Test-Provider (ADR-S105-1).

**Geltungsbereich & Grenze:** Gilt für den **einfachen „Verstoß ablehnen"-Fall**. Hängt die Antwort von weiterem Zustand ab, inspiziert der App-Layer diesen Zustand bewusst, und der DB-Constraint bleibt der Integritäts-Backstop – Beispiel: ein *soft-deleted* Duplikat liefert `409` + Restore-Orchestrierung, **nicht** 422 (ADR-S004-1/S000-2, run-11); dort fängt der Endpoint die `23505` und verzweigt nach Soft-Delete-Zustand (409 vs. 422). Die **Index-Form** (case-sensitiv/-insensitiv, funktional, partiell z. B. `WHERE deleted_at IS NULL`, mehrspaltig) ist pro Constraint zu wählen; sie ist **nicht** Teil dieses allgemeinen Prinzips.

**Abgrenzung Feld-Validierung vs. Cross-Entity:** Feld-Validierung (leer/zu lang) bleibt im Domain-Typ/Endpoint vor dem Insert (ADR-S090-1, collect-all). Eindeutigkeit ist ein **Cross-Entity-Constraint** und gehört an die einzige Stelle, die ihn atomar garantieren kann – die DB (vgl. `architecture.md`: Cross-Entity-Constraints nicht im Typ ausdrückbar).

**Erste Anwendung – Ingredient-Name (run-6):** funktionaler Unique-Index auf `LOWER(name)` (case-insensitiv, ADR-S051-3) über alle Zeilen; `POST /api/ingredients` mappt `23505` → 422 `name` → „Eine Zutat mit dem Namen '{eingegebener getrimmter Name}' existiert bereits." (ADR-S004-1/-S051-2).

**Verworfen:**
- **App-Layer-`AnyAsync`-Check (allein)** – TOCTOU-Race, s. o.
- **App-Check + DB-Constraint + `DbUpdateException`-Handler** – der Handler-Zweig wäre nur durch einen echten Race auslösbar (App-Check fängt sequentielle Fälle vorher ab) → nicht deterministisch testbar, Coverage-Suppression nötig. DB-only vermeidet das.
- **`citext`-Spaltentyp** – Postgres-Extension, zusätzliche Schema-Abhängigkeit; funktionaler `LOWER()`-Index genügt.

---

### ADR-S051-3: Ingredient-Feldregeln: max. Länge, Case-Insensitivität, kein Auto-Capitalize

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, arch:validation

**Entscheidung:**
- `name`: max. 30 Zeichen (nach Trimming gemessen). Case-insensitiver Duplikat-Check: `"Tomaten"` und `"tomaten"` gelten als dieselbe Zutat. Kein Auto-Capitalize – gespeichert wird exakt der getippte Wert nach Trimming (z.B. `"tomaten"` bleibt `"tomaten"`).
- `baseUnit`: max. 20 Zeichen (nach Trimming gemessen).

**Begründung max. Länge:** Keine realen deutschen Zutaten- oder Einheitenbezeichnungen überschreiten diese Grenzen. Verhindert UI-Überlauf.

**Begründung case-insensitiv:** Zutaten sind fachlich identisch unabhängig von Groß-/Kleinschreibung. Nutzer können Schreibfehler nachträglich korrigieren (Update-Vorgang).

---

### ADR-S051-4: Restore via POST /api/ingredients: übernimmt Name und Einheit aus Request

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:post, db:soft-delete

**Entscheidung:** Wenn `POST /api/ingredients` eine soft-deleted Zutat trifft und der Client daraufhin `POST /api/ingredients/{id}/restore` aufruft, übernimmt der Restore-Endpoint den `name` und die `baseUnit` aus dem ursprünglichen POST-Request. Die Zutat erscheint anschließend mit dem neuen Namen und der neuen Einheit.

**Parallelfall (Restore antwortet 409 "bereits aktiv"):** Der Client zeigt die Zutat ohne Fehlerhinweis als aktiv an. Name und Einheit der bereits aktiven Zutat sind nicht kontrollierbar (hängen vom parallelen Restore ab) – daher kein Guarantee über die angezeigte Einheit.

**Präzisiert durch ADR-S111-1 (run-11):** Der Parallelfall zerfällt in zwei Fälle. Trägt die parallel wiederhergestellte Zeile **dieselben** Werte, antwortet der Restore `200` und die Einheit ist sehr wohl vorhersagbar. Nur bei **abweichenden** Werten gilt der Absatz oben – dann kommt `409`, und der Client zeigt den Konflikt an, statt ihn zu verschweigen (ADR-S111-3).

---

### ADR-S051-5: DELETE /api/ingredients/{id}: UI-Fehlermeldung bei 404

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:delete, http:404

**Entscheidung:** `DELETE /api/ingredients/{id}` antwortet mit 404 wenn die Zutat nicht existiert oder bereits soft-deleted ist. UI-Fehlermeldungstext: `"Zutat wurde nicht gefunden."`

---

### ADR-S000-2: Check-Reihenfolge POST /api/ingredients: soft-deleted vor active-duplicate

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:post, arch:validation

**Entscheidung:** Soft-deleted-Check läuft **vor** Active-Duplicate-Check. Dadurch ist es über die API nicht möglich, eine aktive Zutat mit demselben Namen wie eine soft-deleted Zutat anzulegen – der Caller bekommt immer zuerst den 409-Restore-Hinweis.

---

### ADR-S068-1: POST /api/ingredients – 201-Response-Body und Location-Header

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:post, http:201, http:location-header

**Entscheidung:** `POST /api/ingredients` antwortet bei Erfolg mit `201 Created`, Body `{ "id": Guid, "name": string, "baseUnit": string }` und `Location: /api/ingredients/{id}`.

**Begründung:** Body vermeidet einen zweiten GET-Request im Client. Location ist REST-konform. `baseUnit` statt `unit` für Konsistenz mit dem Domänenmodell.

**Verworfen:** 201 ohne Body – Client müsste sofort GET /api/ingredients aufrufen, um die neue Zutat zu kennen.
**Verworfen:** 200 OK – verletzt REST-Semantik für Ressourcen-Erstellung.

---

### ADR-S000-5: DELETE-Semantik: 404 vs. idempotent 204

**Status:** Accepted
**Tags:** scope:cross-cutting, http:delete, http:404, http:204

**Entscheidung:** Die DELETE-Endpoints verhalten sich unterschiedlich je nach Ressource:

| Endpoint | Verhalten bei nicht-existenter / bereits-gelöschter Ressource |
|----------|---------------------------------------------------------------|
| `DELETE /api/ingredients/{id}` | 404 – auch bei bereits soft-deleted |
| `DELETE /api/recipes/{id}` | 404 – auch bei bereits soft-deleted |
| `DELETE /api/planned-recipes/{recipeId}` | 204 (idempotent) – auch wenn nicht vorgemerkt |

**Begründung DELETE → 404:** Nicht-idempotent by design. Ein Client der zweimal DELETE aufruft, soll beim zweiten Mal einen Fehler erhalten – verdeckt echte Fehler (z.B. doppelter Aufruf durch Bug).

**Begründung Vormerkungen → 204:** Die Vormerkungen sind ein Set ohne Ownership-Semantik. "Ist nicht drin" und "wurde gerade entfernt" sind äquivalente Zustände. Race-Conditions sollen transparent sein.

**Addendum – Reihenfolge relativ zum If-Match-Check:** Seit `DELETE /api/ingredients/{id}` als erster mutierender Single-Resource-Endpoint auch If-Match prüft (ADR-S058-1), stellt sich die Frage, welcher Check zuerst greift, wenn beide zuschlagen (Ressource nicht (mehr) aktiv UND If-Match fehlt/ist stale). Entscheidung: **Not-Found-Check läuft immer zuerst.** Eine bereits soft-deleted oder nie existente Ressource liefert 404, unabhängig davon ob If-Match fehlt (sonst 428) oder stale ist (sonst 412). Begründung: 404 ist die eindeutigere, für den Client handlungsleitendere Aussage ("es gibt nichts zu aktualisieren") – ein 412 würde fälschlich suggerieren, die Ressource existiere noch und ein Retry mit frischem ETag könnte helfen. Gilt analog für `DELETE /api/recipes/{id}`, sobald dort If-Match eingeführt wird.

**Addendum – gleichzeitiges Doppel-DELETE:** Zwei Clients löschen dieselbe aktive Ressource gleichzeitig, beide mit demselben (zum Zeitpunkt des Sendens gültigen) If-Match. Der erste Request gewinnt (204, Soft-Delete). Der zweite Request findet die Ressource beim Not-Found-Check noch als aktiv vor (Race gegen den ersten Commit) und erreicht den EF-Concurrency-Check – dessen `OriginalValue` ist inzwischen stale → **412**, nicht 404. Das ist optimistic-concurrency-korrekt (kein Re-Read zwischen Not-Found-Check und Save) und self-healing: ein Retry des Verlierers liest die Ressource neu ein und erhält dann korrekt 404 (jetzt soft-deleted).

---

### ADR-S108-1: GET /api/ingredients liefert per-Zeile xmin-ETag im DTO (If-Match-Quelle für DELETE aus der Liste)

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:get, http:etag, db:xmin, arch:caching

**Entscheidung:** `GET /api/ingredients` nimmt in jedes `IngredientDto` ein Feld `etag` auf – der xmin-Wert der Zeile, hex-kodiert im selben Format wie der Single-Resource-ETag (`XminETag.Format`, lowercase `"{xmin:x8}"`, ADR-S106-1). Die GET-Query selektiert xmin je Zeile mit (`EF.Property<uint>(i, "xmin")`). Das Frontend verwendet diesen Wert als `If-Match` beim `DELETE` (und künftig PUT/PATCH) einer aus der Liste geladenen Zutat.

**Begründung:** Der mutierende Single-Resource-`DELETE` verlangt If-Match (ADR-S058-1/-2, 428 ohne). Für eine aus dem Collection-GET geladene Zutat gab es bisher keine ETag-Quelle: der Collection-ETag (Content-Hash im Response-Header, ADR-S058-3/S084-1) identifiziert die *ganze* Liste, nicht die einzelne Zeile, und ein Single-Resource-`GET /{id}` existiert bewusst nicht (ADR-S106-1). Der per-Zeile-ETag im Body schließt die Lücke ohne Extra-Roundtrip.

**Abgrenzung zweier ETag-Mechanismen (koexistieren):** (1) **Collection-Content-Hash-ETag** im *HTTP-Response-Header* (`If-None-Match` → 304, Caching der ganzen Liste) – unverändert von der Middleware gebildet. (2) **Per-Zeile-xmin-ETag** als *Body-Feld* je DTO (`If-Match` → Optimistic Concurrency der einzelnen Zeile). Unterschiedliche Träger (Header vs. Body), unterschiedliche Zwecke – kein Konflikt.

**Geltungsbereich – `IngredientDto` bleibt ein Typ, der POST-201-Body trägt `etag` mit:** `IngredientDto` wird von `GET /api/ingredients` und `POST /api/ingredients` (201) geteilt. Das `etag`-Feld wird dem gemeinsamen Record hinzugefügt; der POST füllt es aus dem xmin, den er für den `ETag`-Response-Header (ADR-S106-1) ohnehin bereits liest. Begründung: (1) der Frontend-Typ `Ingredient` (`services/ingredientsApi.ts`) führt `etag` als *required* und ist Rückgabetyp von `createIngredient` – ein POST ohne `etag` machte den Typ zur Lüge und lieferte beim direkten Weiterverwenden der POST-Antwort ein `If-Match: undefined`; (2) ein zweites, fast identisches Listen-DTO kostet einen Typ plus Mapping ohne Gegenwert. Der Wert ist per Integrationstest abgedeckt (Kategorie-1-Protokolltest nach ADR-S106-3, kein US-Tag) – nicht ungetestet mitgeschleppt.

**Verworfen:** Single-Resource-`GET /{id}` als ETag-Quelle – zusätzlicher Roundtrip vor jedem DELETE; ADR-S106-1 hatte ihn bewusst weggelassen. DELETE ohne If-Match für den Listen-Flow – Verstoß gegen ADR-S058-1. Separates `IngredientListItemDto` nur für den GET – strikteste YAGNI-Lesart, aber Typ+Mapping-Kosten ohne Gegenwert und lässt die Frontend-Typ-Lüge bestehen.

---

### ADR-S108-2: Restore-Endpoint POST /api/ingredients/{id}/restore – minimaler Undo-Restore, ohne If-Match

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:post, db:soft-delete, http:etag

**Entscheidung:** Der Restore-Endpoint `POST /api/ingredients/{id}/restore` reaktiviert eine soft-deleted Zutat (`DeletedAt = null`). In seiner ersten Fassung – der direkte „Rückgängig"-Undo unmittelbar nach dem eigenen Löschen – arbeitet er **ohne Request-Body** (Name und Einheit der Zeile bleiben unverändert) und **ohne If-Match-Pflicht**. 404, wenn die id nicht existiert.

**If-Match-Ausnahme (bewusste Abweichung von ADR-S058-1):** ADR-S058-1 verlangt If-Match für *alle* mutierenden Single-Resource-Endpoints. Restore ist ausgenommen, weil: (1) Mahl ist eine Single-User-App (ADR-S054-4) – kein reales Concurrency-Fenster; (2) der Undo folgt direkt auf das eigene DELETE, dessen 204-Response keinen neuen ETag liefert – ein If-Match-Zwang würde einen künstlichen ETag-Rücktransport im DELETE-Response erzwingen, ohne Concurrency-Nutzen (YAGNI). Die Ausnahme ist auf diesen Endpoint begrenzt; DELETE/PUT/PATCH behalten If-Match.

**Geltungsbereich:** Nur der minimale id-basierte Restore ohne Body. Werte-Übernahme aus einem Request, die POST-409-Orchestrierung und der „bereits aktiv"-409-Fall (ADR-S004-1/S051-4/S051-2) sind nicht Teil dieser Entscheidung.

**Überholt durch ADR-S111-1 (run-11):** Der Body ist inzwischen Pflicht und der Erfolgs-Status `200` + DTO statt `204`. Unverändert gültig bleiben die If-Match-Ausnahme und der 404-Pfad samt Test-Autorisierung unten.

**404-Pfad ist test-autorisiert, obwohl kein Gherkin-Szenario ihn fordert (Addendum S108):** Der Test `RestoreIngredient_NonExistentId_Returns404WithNotFoundDetail` trägt bewusst keinen US-Tag. Begründung: Der Null-Check im Endpoint ist **strukturell erzwungen**, nicht optional – ohne ihn liefe der Restore auf einer nicht existenten id in eine `NullReferenceException` und damit, mangels globalem Exception-Handler, in einen rohen 500. Der Guard muss also existieren, und die 404-Antwort ist oben in dieser ADR bereits als Kontrakt festgelegt. Der Test deckt genau diesen ADR-festgelegten Kontrakt ab und ist damit ein Protokolltest im Sinne von ADR-S106-3 Kategorie 1. **Abgrenzung:** Das ist *keine* Vorwegnahme der Restore-Fehler-UI (späterer Lauf) – getestet wird ausschließlich die Server-Antwort, nicht die Reaktion des Frontends darauf. Der Erfolgspfad-Test des Restore ist demgegenüber szenario-getrieben und trägt deshalb den `US904_HappyPath_`-Tag.

**Verworfen:** Restore mit If-Match – bräuchte ETag-Rücktransport im DELETE-204 ohne Concurrency-Nutzen (Single-User-App). Undo über den POST-409-Reaktivierungs-Flow – das ist Sache der Reaktivierungs-Funktion; ihn für den Undo vorzubauen zöge sie vor. Undo via Neu-Anlegen (neuer POST, neue id) – erzeugt stille Inkonsistenz (ADR-S004-1 verworfen).

---

### ADR-S108-3: Undo-Toast deckt nur den letzten Löschvorgang ab (kein Snackbar-Stacking)

**Status:** Accepted
**Tags:** scope:feature, story:us-904, frontend:react, arch:error-handling

**Entscheidung:** Der „Rückgängig"-Undo nach dem Löschen einer Zutat hält **genau einen** Löschvorgang vor – den zuletzt ausgeführten. Löscht der Nutzer eine zweite Zutat, bevor er den ersten Undo-Toast genutzt hat, ersetzt der neue Toast den alten; der Undo-Weg für die erste Zutat entfällt ersatzlos. Snackbar-Stacking (mehrere gleichzeitige Undo-Toasts) wird bewusst **nicht** implementiert.

**Begründung:** Der Zustand ist als `DeletedIngredient | null` modelliert (ein Wert, kein Stack) – das hält „Toast offen ohne zugehörige Zutat" strukturell unmöglich. Mehrfach-Undo fordert kein Szenario, und der Aufwand (Map-Modellierung, gestapelte Toasts, Positionierung, eigene Szenarien und Tests) steht in keinem Verhältnis zum Nutzen: Der Sonderfall verlangt zwei Löschungen innerhalb der 6-Sekunden-Toast-Dauer.

**Bekannte Konsequenz (bewusst getragen):** Für die überschriebene Zutat existiert derzeit **kein** UI-Weg zurück – es gibt keinen Papierkorb und keine Liste gelöschter Zutaten. Die Zeile ist nur soft-deleted (`DeletedAt`, ADR-S000-6), also nicht verloren, aber bis zur Reaktivierungs-Funktion (run-11: erneutes Anlegen unter gleichem Namen reaktiviert die Zeile) nur über die API erreichbar. Das ist eine Abweichung vom Wortlaut der UX-Guideline Prinzip 5 Stufe 1 („Soft-Delete + Wiederherstellungsmöglichkeit im UI") für diesen Sonderfall – hier dokumentiert statt stillschweigend in Kauf genommen. Quelle: functional-correctness-auditor, Review run-8.

**Verworfen:** Snackbar-Stacking via Map (id → DeletedIngredient) – korrekt, aber ein eigener Entwurfsschritt weit über den Lauf hinaus. Undo-Weg über einen Papierkorb-Screen – neue Fläche ohne Story. Zweites Löschen sperren, solange ein Undo offen ist – bestraft den Normalfall für einen Randfall.

---

### ADR-S135-7: Löschsperre für verwendete Zutaten – Meldung an der Zeile, Toast erst nach der Antwort (MVP-Stufe von US-602)

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, story:us-904, frontend:react, arch:error-handling

**Entscheidung:**
- Eine Zutat, die in einem Rezept verwendet wird – mit oder ohne Menge –, lässt sich nicht löschen. Der Server prüft die Verwendung beim Löschen, nicht der Client anhand der beim Laden bekannten Daten.
- Die Meldung erscheint an der Zeile der Zutat in der Zutaten-Liste: `"Zutat '{name}' wird im Rezept '{r1}' verwendet und kann nicht gelöscht werden."`, bei mehreren `"… in den Rezepten '{r1}', '{r2}' und '{r3}' verwendet …"`. Genannt werden höchstens drei Rezepte, alphabetisch (deutsches Locale, ohne Unterschied der Groß-/Kleinschreibung); weitere nur als Anzahl („und einem weiteren", „und 2 weiteren") – nach der Regel „Länge begrenzen" der UX-Guideline.
- Die Meldung bleibt stehen, bis auf der Seite erneut gelöscht oder die Seite verlassen wird.
- Der Toast „{name} gelöscht" samt „Rückgängig" erscheint erst mit der erfolgreichen Antwort des Servers. Eine gesperrte Löschung ist keine Löschung: Sie lässt Toast und „Rückgängig" einer zuvor gelöschten Zutat bestehen (ADR-S108-3).

**Begründung:** Ein Rezept, das auf eine gelöschte Zutat verweist, hätte kein definiertes Verhalten. Die Meldung gehört nah an das auslösende Element; als Toast würde sie den Rückgängig-Toast überdecken, und Stapeln schließt ADR-S108-3 aus. Ob eine Löschung gesperrt ist, steht erst mit der Antwort fest – ein Toast davor böte „Rückgängig" für eine Löschung, die nie stattfand. Die Prüfung im Client verfehlte Rezepte, die erst nach dem Laden der Seite angelegt wurden.

**Verworfen:**
- **Fremdschlüssel allein** – Zutaten werden soft-gelöscht (ADR-S000-6), der Fremdschlüssel greift dabei nicht.
- **Meldung als Toast** – s. Begründung.
- **Löschen erlauben und das Rezept die Zutat als „gelöscht" zeigen lassen** – verschiebt das Problem in jede Ansicht, die Rezept-Zutaten liest.

---

### ADR-S111-1: Restore-Contract mit Pflicht-Body – idempotent bei gleichen Werten, 409 bei abweichenden

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:post, http:409, db:soft-delete, arch:validation

**Entscheidung:** `POST /api/ingredients/{id}/restore` verlangt ab run-11 einen **Pflicht-Body** `{ name, baseUnit }` und antwortet:

| Zustand der Zeile | Antwort |
|---|---|
| soft-deleted | `200` + `IngredientDto` – `DeletedAt = null`, Name und Einheit aus dem Request übernommen (ADR-S051-4) |
| aktiv, Werte **exakt identisch** zum Request | `200` + `IngredientDto` – kein Schreibvorgang nötig, der Zielzustand ist bereits erreicht |
| aktiv, Werte **abweichend** | `409` + `{ "code": "ingredient_already_active", "ingredient": { id, name, baseUnit, etag } }` – der aktuelle Stand geht mit, damit der Client ihn benennen kann (ADR-S111-3) |
| id existiert nicht | `404` (unverändert, ADR-S108-2) |

Der Body durchläuft **dieselbe Validierung wie der POST** (`ToDomain()`, field-keyed 422 nach ADR-S090-1/S051-2/S051-3). Ohne sie ließe sich über den Restore ein leerer oder zu langer Name persistieren, den der POST verbietet – die Invariante aus ADR-S051-3 gälte dann nur für einen der beiden Schreibpfade. Der Validierungs-Zweig ist damit **strukturell erzwungen** und trägt einen Protokolltest nach ADR-S106-3 Kategorie 1 (kein US-Tag), analog zur 404-Autorisierung in ADR-S108-2.

**Prüfreihenfolge im Restore: Body-Validierung (422) vor Ressourcen-Auflösung (404).** Ein kaputter Body wird beantwortet, bevor die id nachgeschlagen wird – die übliche Reihenfolge; liefe die Validierung per Filter/Attribut, käme sie ohnehin zuerst. Das ist **kein** Widerspruch zu ADR-S000-5s Addendum „Not-Found dominiert": Dort ging es um Not-Found vs. **Precondition** (If-Match), und die Begründung war, dass ein `412` fälschlich suggeriert, die Ressource existiere noch und ein Retry mit frischem ETag könne helfen. Ein `422` erhebt diese Suggestion nicht – es redet über den Request-Body, nicht über den Zustand der Ressource. Die Dominanz-Regel gilt also weiterhin gegenüber Preconditions, nicht gegenüber Body-Validierung.

**Gleichheit ist exakt-ordinal auf beiden Feldern.** Auch eine abweichende Schreibweise (`"mehl"` vs. `"Mehl"`) ist ein Konflikt, obwohl der Duplikat-Check case-insensitiv arbeitet (ADR-S051-3). Begründung: Die Case-Insensitivität beantwortet die Frage „ist das dieselbe Zutat?", hier steht aber die andere Frage im Raum – „verändere ich einen Wert, den jemand anders gesetzt hat?". Auf die antwortet nur ein zeichengenauer Vergleich. Eine Ausnahme für Schreibweisen wäre ein Sonderfall ohne scharfe Grenze.

**Warum idempotent statt durchgängig 409 (Abgrenzung zu ADR-S051-4):** Der Endpoint hat kein If-Match (ADR-S108-2), Lost Update ist also nicht generell ausgeschlossen. Ein 409 allein für „Zeile ist bereits aktiv" finge nur einen von mehreren Überschreib-Wegen ab und suggerierte einen Schutz, den der Endpoint konstruktiv nicht bietet. Entscheidend ist nicht der Zustand, sondern ob der Request fremde **Werte** verändert – deshalb löst der Wertevergleich aus, nicht die Zustandsprüfung. Sind die Werte gleich, gibt es nichts zu schützen: der Client wollte genau diesen Zustand und bekommt ihn.

**Addendum zu ADR-S051-4 (Parallelfall präzisiert):** Dort hieß es, im Parallelfall antworte der Restore mit 409 und Name/Einheit der aktiven Zutat seien „nicht kontrollierbar". Das gilt ab hier nur noch für den Fall **abweichender** Werte. Bei identischen Werten ist die Einheit sehr wohl vorhersagbar – das treibende Szenario („Reaktivierung gelingt auch wenn Zutat parallel mit denselben Daten wiederhergestellt wurde") assertiert sie deshalb.

**Addendum zu ADR-S108-2 (Body und Erfolgs-Status revidiert):** Der bodylose Restore mit `204` entfällt. Der Undo-Pfad (run-8/9) schickt die unveränderten Werte der gelöschten Zutat mit – für ihn ein No-op, der aber einen einzigen Codepfad im Endpoint erhält. `DeletedIngredient` trägt dafür zusätzlich `baseUnit`. Unverändert gültig bleiben aus ADR-S108-2: die If-Match-Ausnahme und der 404-Pfad samt Test-Autorisierung.

**Addendum (run-11-Nachbesserung) – zwei Fehlerzweige des Schreibpfads ergänzt.** Mit diesem ADR wurde der Restore vom bloßen `DeletedAt`-Clear zu einem allgemeinen Schreib-Endpoint und braucht damit dieselbe Exception-Behandlung wie jeder andere Schreibpfad – das Projekt hat keinen globalen Exception-Handler, jeder Schreibpfad behandelt seine DB-Fehler selbst. Zwei Fälle schlugen sonst als roher `500` durch:

- **Zwei überlappende Restores derselben soft-deleted Zeile → `200` oder `409`, nie `500`.** `xmin` ist in `Infrastructure/MahlDbContext.cs` auf **Entity**-Ebene als Concurrency-Token konfiguriert – EF hängt es an *jedes* UPDATE, nicht nur an das des DELETE mit If-Match. Lesen beide Requests die Zeile, bevor der erste committed hat, fliegt der Verlierer mit `DbUpdateConcurrencyException`. Fachlich ist das genau der Fall „aktiv, als der Schreibvorgang ankam": Die Zeile wird neu geladen und die Antwort an dieselbe Wertevergleich-Logik delegiert wie bei einer von vornherein aktiven Zeile, statt sie zu duplizieren. Nur so bekommt der häufigste reale Auslöser – Doppelklick auf „Rückgängig", also identische Werte – korrekt `200` statt eines fälschlichen Konflikts. Das Race-Fenster ist dabei enger, als „Doppelklick" nahelegt: Ist der erste Restore schon committed, wenn der zweite liest, läuft der zweite ohne Exception durch den Aktiv-Zweig.
- **Request-Name kollidiert mit einer *anderen* Zeile → `422` `name_duplicate`.** Der Restore schreibt auf die eindeutigkeitsbeschränkte Name-Spalte (ADR-S105-2/S051-3); ein Name, der eine andere Zeile trifft, verletzt `IX_Ingredients_Name_Lower` genauso wie beim POST und wird deshalb auf denselben field-keyed 422 abgebildet (ADR-S090-1). Über die aktuelle UI nicht erreichbar – der Client sendet nur LOWER-gleiche Namen –, über die API sehr wohl.

**Kein Test für den Concurrency-Zweig, stattdessen begründete Stryker-Suppression (ADR-S041-9).** Beim DELETE lässt sich ein stale `xmin` von außen über den If-Match-Header injizieren; der Restore nimmt kein If-Match (s. o.), lesendes SELECT und schreibendes UPDATE liegen beide innerhalb **desselben** Requests, ohne Injektionspunkt dazwischen. Ein echter `Task.WhenAll`-Race wäre interleaving-abhängig und damit flaky – ein flaky Test ist schlechter als eine ehrliche, begründete Suppression. Der Index-Kollisions-Zweig ist dagegen direkt testbar und trägt einen Protokolltest nach ADR-S106-3 Kategorie 1. Quelle: functional-correctness-auditor, Review run-11.

**Verworfen:** Optionaler Body (bodylos → 204 für den Undo, mit Body → 200 für die Reaktivierung) – ließe run-8/9 unberührt, kostet aber zwei Erfolgs-Statuscodes und zwei dauerhaft zu testende Zweige an einem Endpoint, dessen zweiter Pfad nur historisch existiert. Durchgängiges 409 bei aktiver Zeile (Wortlaut ADR-S051-4) – dritter Antwort-Zweig, und `createIngredient` könnte im 409-Fall kein `Ingredient` liefern, was den Rückgabetyp zur Lüge machte (dasselbe Argument wie in ADR-S108-1). Idempotenz **ohne** Wertevergleich (immer 200, letzter Schreiber gewinnt) – überschreibt fremde Werte ohne jeden Hinweis.

---

### ADR-S111-2: POST-Konflikt-Verzweigung via Lookup **nach** der Unique-Violation

**Status:** Accepted
**Tags:** scope:feature, resource:ingredients, http:post, http:409, arch:validation, db:constraint

**Entscheidung:** `POST /api/ingredients` unterscheidet die beiden Duplikat-Fälle (aktiv → 422, soft-deleted → 409 `{ code, id }`, ADR-S004-1/S000-2) anhand eines Lookups, der **erst nach** der abgelehnten Insert-Operation läuft: Die `DbUpdateException` (Postgres `23505` auf `IX_Ingredients_Name_Lower`) wird wie bisher gefangen, das nicht persistierte Entity aus dem ChangeTracker gelöst, dann die konfligierende Zeile über `LOWER(name)` gelesen. `DeletedAt != null` → 409, sonst → 422.

**Begründung:** ADR-S105-2 verwirft einen App-Layer-Check *als Durchsetzungsmechanismus* der Eindeutigkeit (TOCTOU). Dieser Lookup setzt nichts durch – die Eindeutigkeit hat die DB bereits durchgesetzt, der Insert ist abgelehnt. Er entscheidet nur noch, **welche** Fehlerantwort der Client bekommt, und liegt damit außerhalb der von ADR-S105-2 adressierten Race. Der Index umfasst bewusst auch soft-deleted Zeilen (ADR-S000-2), weshalb genau diese Verzweigung nötig ist.

**Bekannte Race (bewusst getragen):** Ändert sich der Zustand der Zeile zwischen Violation und Lookup, bekommt der Client die jeweils andere der beiden Antworten. Beide Zweige sind für ihn behandelbar (422 zeigt die Meldung, 409 startet die Reaktivierung), der Ausgang ist also in beiden Richtungen definiert.

**Findet der Lookup keine Zeile,** obwohl die DB gerade eine Unique-Violation gemeldet hat, ist das strukturell unerreichbar (es gibt keinen Hard-Delete). Der Guard fällt auf die 422-Duplikat-Antwort zurück und trägt eine begründete Stryker-Suppression – ein Test dafür ließe sich nicht schreiben.

**Addendum (S132) – der Fall ist erreichbar, nur nicht herstellbar.** „Strukturell unerreichbar" gilt nicht mehr, seit Restore Name und Einheit aus dem Request übernimmt (ADR-S111-1, run-11): Benennt ein paralleler Restore die kollidierende soft-deleted Zeile zwischen abgelehnter Insert-Operation und Lookup um, findet der Lookup nichts. Über HTTP ist dieses Fenster nicht deterministisch zu öffnen – der Zweig gehört damit zur Race-Kategorie in ADR-S041-9 (Addendum S132) und ist von der Coverage ausgeschlossen. Die im Absatz oben genannte Stryker-Suppression existiert im Code nicht und ist auch nicht nötig: Für den Zweig erzeugt Stryker.NET nur die Equality-Mutation `conflicting is not null`, und die tötet der 409-Test auf eine soft-deleted Zeile; einen Entfernungs-Mutanten für das `return` erzeugt es nicht (S132, Mutanten-Liste im JSON-Report geprüft).

**Verworfen:** Vorab-Prüfung „existiert der Name (auch soft-deleted)?" vor dem Insert – genau das Check-then-Insert-Muster, das ADR-S105-2 aus TOCTOU-Gründen verwirft. Partieller Unique-Index nur auf aktive Zeilen (`WHERE DeletedAt IS NULL`) – erlaubte zwei Zeilen gleichen Namens nebeneinander und bricht ADR-S000-2.

---

### ADR-S111-3: Reaktivierungs-Konflikt im UI – Dialog schließt, Snackbar nennt den gespeicherten Stand

**Status:** Accepted
**Tags:** scope:feature, story:us-904, resource:ingredients, frontend:react, arch:error-handling

**Entscheidung:** Antwortet der Restore mit `409 ingredient_already_active` (ADR-S111-1), **schließt der Anlege-Dialog** wie im Erfolgsfall, die Liste wird neu geladen, und der Nutzer bekommt eine Snackbar mit dem Text:

> `'{eingegebener Name}' wurde zwischenzeitlich an anderer Stelle wiederhergestellt (z. B. auf einem anderen Gerät). Gespeichert ist '{aktueller Name}' mit der Einheit '{aktuelle Einheit}'.`

Die Werte für den zweiten Satz stammen aus dem `ingredient`-Objekt des 409-Bodys; der Text wird im Frontend gebildet (wie bei allen 409-Antworten, die der Client logisch verarbeitet – ADR-S004-1/S090-1). Der eingegebene Name geht **getrimmt** in den Text – jede andere nutzersichtbare Wiedergabe einer Eingabe ist es auch (ADR-S051-1/S051-2), und ein Wert mit unsichtbaren Leerzeichen in Anführungszeichen arbeitet gegen den Zweck der Meldung.

**Der Text nennt bewusst nur den gespeicherten Stand, nicht die eigene Eingabe.** Naheliegend wäre, die Differenz auszuformulieren („…, nicht '{eigene Einheit}'"). Das scheitert an der Generik: Der Konflikt kann ebenso im **Namen** liegen (abweichende Schreibweise bei gleicher Einheit) – dann stünde dort „Einheit 'g', nicht 'g'". Der Nutzer sieht seine eigene Eingabe ohnehin gerade noch im Dialog; was ihm fehlt, ist der fremde Stand.

**Auto-Hide 10000 ms – bewusst länger als der Undo-Toast (6000 ms).** Die ursprüngliche Festlegung „identisch zum Undo-Toast" war ein Konsistenz-Default ohne Blick auf die Textlänge: Diese Meldung ist rund zehnmal so lang wie „X gelöscht", besteht aus zwei Sätzen und führt ein Konzept ein (parallele Reaktivierung), das im UI sonst nirgends vorkommt. MUIs Pause-bei-Hover greift auf dem priorisierten Touch-Gerät nicht. Die Dauern der beiden Toasts sind damit **absichtlich verschieden** – sie gehören nicht in eine gemeinsame Konstante. Quelle: ux-ui-auditor, Review run-11.

**Begründung Dialog schließt:** Der Vorgang ist abgeschlossen – die Zutat existiert danach, nur mit fremden Werten. Im Dialog gäbe es nichts zu korrigieren: erneutes Speichern liefe in den 422-Duplikat-Fehler, weil die Zeile jetzt aktiv ist. Ein offen bleibender Dialog mit Fehlermeldung (das Muster der Feld-Validierung) suggerierte eine Korrekturmöglichkeit, die es nicht gibt. Die Meldung nennt beide Seiten – die eigene Eingabe und den gespeicherten Stand – damit der Nutzer die Differenz selbst sieht, statt nur zu erfahren, dass „etwas schiefging".

**Bekannte Konsequenz (bewusst getragen):** Löscht der Nutzer erst eine Zutat (Undo-Toast steht) und läuft unmittelbar danach in diesen Konflikt, sind zwei Snackbars gleichzeitig sichtbar. Kein Stacking-Konzept – dieselbe Abwägung wie in ADR-S108-3, verschärft weder Datenlage noch Bedienbarkeit.

**Ein erfolgreiches Anlegen verwirft den Undo-Zustand (Addendum run-11-Nachbesserung).** Der `onSuccess` des Anlege-Vorgangs ruft `dismissUndo()`. Grund: Vor run-11 konnte eine soft-deleted Zeile ausschließlich durch den Undo selbst wieder aktiv werden – der Toast konnte gar nicht veralten. Die Reaktivierung ist ein **zweiter** Weg zurück und macht die Aussage „X gelöscht" samt „Rückgängig"-Button falsch, sobald sie greift: Der Toast behauptete einen Zustand, den es nicht mehr gibt (UX-Guideline Prinzip 1), und ein Klick darauf liefe in den `409`-Zweig, den der Client als Erfolg wertet – die Aktion verpuffte ohne Wirkung und ohne Rückmeldung (Prinzip 3). Bemerkenswert: Der Wertevergleich aus ADR-S111-1 verhindert dabei bereits das Schlimmere – ohne ihn würde der veraltete Undo die soeben eingegebene Einheit still durch die alte ersetzen, ein Lost Update auf den eigenen Daten des Nutzers. Quelle: functional-correctness-auditor, Review run-11.

**Verworfen:** Fehlermeldung im geöffneten Dialog (Muster der 422-Feldfehler) – suggeriert eine nicht existierende Korrekturmöglichkeit. Stiller Erfolg ohne Hinweis – der Nutzer glaubte sonst, seine Einheit sei gespeichert. Meldungstext vom Server – der 409 ist eine vom Client logisch verarbeitete Antwort, sein Body trägt Daten, keine Anzeige-Texte (Abgrenzung zu den fixen 422-Texten aus ADR-S051-2).

---

## Recipes-Endpoints

### ADR-S027-1: StepNumber: serverside vergeben, nicht im DTO

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, arch:domain-type

**Entscheidung:** `StepNumber` wird vom Server als `(Index + 1)` der eingehenden Steps-Liste vergeben (1-basiert). Es erscheint ausschließlich in der DB-Entität (`Step.StepNumber`) und zur Sortierung. Es ist **nicht** Teil des Domain-Objekts und **nicht** Teil des `StepDto` – das DTO enthält nur `instruction`.

**Begründung:** Clients senden eine geordnete Liste – die Listenposition ist die Reihenfolge. Eine separate `stepNumber`-Angabe wäre redundant und fehleranfällig (Inkonsistenz zwischen Listenposition und Wert möglich).

---

### ADR-S020-1: Quantity: `Quantity`-Sum-Type, NULL = "nach Geschmack"

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, arch:sum-type, arch:domain-type, db:ef-core

**Entscheidung:** `RecipeIngredient.Quantity` ist ein `Quantity`-Sum-Type mit zwei Varianten: `PositiveDecimal` und `Unspecified`. `Unspecified` bedeutet "nach Geschmack" / Menge nicht angegeben. 0 ist kein gültiger Wert. `Unit` ist ebenfalls `Unspecified` wenn `Quantity` `Unspecified` ist, ansonsten NOT NULL.

In der DB: `decimal(7,3)?`, NULL = `Unspecified`. `decimal?` als **Parameter** von `Create()` bleibt erlaubt (Systemgrenze zu DTO/Primitives).

Generierungslogik: `Unspecified` = 0 bei Aggregation; wenn alle `Unspecified` → Ergebnis `Unspecified`.

**Verworfen:** `Quantity = 0` als Sentinel – 0 ist ein valider Eingabefehler, kein fachlicher Zustand.
**Verworfen:** `decimal?` als Domain-Property-Typ – verletzt "Make Illegal States Unrepresentable".

**Addendum (S141) – Einheit nicht Teil von `Quantity`:** Seit ADR-S135-2 ist die Einheit einer Rezept-Zutat immer die Basiseinheit der Zutat. Sie ist damit keine eigene Angabe der Rezept-Zutat mehr: `Quantity` trägt nur den Zahlwert (`Specified(decimal)` | `Unspecified`), eine Einheiten-Spalte gibt es nicht, und `Unit` „ist NOT NULL, wenn eine Menge da ist" gilt über die Basiseinheit der referenzierten Zutat. Ein eigener Constraint-Typ für den Zahlwert entsteht mit den Mengenregeln (> 0, Nachkommastellen, Maximum), vorher hätte er keine Regel. Verworfen: Einheit in `Quantity` mitführen – eine zweite Quelle für einen Wert, der aus der Zutat folgt, und ein ungetesteter Fehlerzweig beim Aufbau aus der Zeile.

---

### ADR-S012-1: RecipeSource: Mutual Exclusion zwischen URL und Bild

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, arch:domain-type, arch:validation

**Entscheidung:** Ein Rezept kann entweder eine `SourceUrl` (externe URL) oder ein Quellbild (`HasSourceImage = true`) haben, nie beides. In Request und Response sind `sourceUrl` und `sourceImageBase64`/`sourceImageUrl` gegenseitig exklusiv.

---

### ADR-S039-1: `System.Uri` als BCL-Primitive in `Create()`-Parametern

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, arch:domain-type, arch:validation

**Entscheidung:** `System.Uri` wird direkt als Parameter in `Recipe.Create(Uri? sourceUrl)` akzeptiert. `new Uri("")` wirft `UriFormatException`, `new Uri(null)` wirft `ArgumentNullException` – ein leeres/null Uri-Objekt ist nicht konstruierbar. Fachliche Invarianten (Absolutheit) werden per Guard in `Create()` geprüft.

**Verworfen:** `NonEmptyUri` als eigener Typ – unnötig, da `Uri` die strukturelle Garantie bereits mitbringt.

---

### ADR-S039-2: STJ serialisiert `Uri` via `OriginalString` – Round-Trip ohne Normalisierung

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, db:ef-core

**Entscheidung:** `url.OriginalString` in `explicit operator string?` für das DB-Mapping. STJ nutzt intern ebenfalls `OriginalString` zur Serialisierung. Round-Trip konsistent: POST-Body `"https://example.com"` → DB → GET-Response `"https://example.com"`.

**Verworfen:** `url.AbsoluteUri` – normalisiert beim Speichern (`"https://example.com"` → `"https://example.com/"`), Originalstring des Clients geht verloren.

---

### ADR-S039-3: `GET /api/recipes`: 500 bei korrupter DB-URL (kein silent null)

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, http:get, arch:error-handling

**Entscheidung:** `GetAll` und `GetById` liefern `500` + `application/problem+json` wenn eine `SourceUrl` in der DB korrupt ist (`ToSummaryDtoOrError()` + `Sequence()`). `null` hat keinen validen semantischen Wert – "korrupte Daten ignorieren" wurde abgelehnt.

---

### ADR-S135-2: Rezept-Zutaten als Freitextzeilen, beim Speichern auf dem Server zerlegt

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, arch:validation

**Entscheidung:** Das Formular „Rezept anlegen" (US-602) hat für die Zutaten ein mehrzeiliges Feld, eine Zutat je Zeile. Der Request trägt die Zeilen als Text; zerlegt wird beim Speichern auf dem Server. Leere Zeilen und Zeilen aus Leerraum werden übergangen, die Reihenfolge der Zeilen ist die Reihenfolge im Rezept. Jede Zeile wird normalisiert (ADR-S135-1) und dann so zerlegt:
1. **Menge:** Beginnt die Zeile mit einer Ziffer, ist das erste Wort die Menge. Gültig ist sie nur aus Ziffern, optional mit einem Komma und weiteren Ziffern. Werte nach ADR-S020-1: größer als 0, höchstens 3 Nachkommastellen (Nullen am Ende zählen nicht), höchstens 9999,999; gerechnet wird exakt dezimal. Verletzt eine Menge mehrere Regeln, gilt die erste in der Reihenfolge Zahlform → größer als 0 → Nachkommastellen → Maximum.
2. **Mit Menge:** Ist der Rest der Name einer aktiven Zutat, fehlt die Einheit. Sonst ist bei mehreren Wörtern das erste die Einheit und der Rest die Zutat; ein einzelnes Wort ist die Zutat. Die Einheit muss die Basiseinheit der Zutat sein.
3. **Ohne Menge:** Die ganze Zeile ist die Zutat, Menge und Einheit sind `Unspecified` (ADR-S020-1).
4. Namen und Einheiten werden ohne Unterschied der Groß-/Kleinschreibung verglichen. Soft-gelöschte Zutaten gelten als nicht gefunden.
5. Jede Zutat steht höchstens einmal im Rezept. Geprüft wird das im Speicher innerhalb des Aggregats und mit den übrigen Zeilen gemeldet; ein Unique-Index (Rezept, Zutat) ist als Absicherung zulässig, trägt aber keine Meldung.

Jede fehlerhafte Zeile bekommt genau eine Meldung, die die Zeile zitiert (Texte: ADR-S051-2, Addendum S135); alle Meldungen gehen gesammelt in Zeilenreihenfolge auf den Key `ingredients` (ADR-S090-1). Eine fehlerhafte Zeile zählt nicht als Zutat; „Rezept muss mindestens eine Zutat haben." gilt nur, wenn keine nicht leere Zeile da ist.

**Begründung:** Erfasst wird beim Übertragen einer Vorlage, in der Zutaten schon als „Menge Einheit Zutat" stehen; zeilenweises Abtippen oder Einfügen ist dafür der kürzeste Weg. Die Grammatik deckt die Schreibweisen ab, die in der Rezeptsammlung des Users häufig sind (Namen aus mehreren Wörtern, Einheit mit Punkt wie „Pck.", Name ohne Menge). Eine Menge ohne Einheit („1 Zwiebel") wird ausdrücklich abgelehnt, damit sie nicht still mit Menge, aber ohne Einheit gespeichert wird – gegen ADR-S020-1. Die Zahlform ist bewusst eng: Vorzeichen, ein Komma oder Punkt am Anfang („+5", „,5") tippt niemand absichtlich ein; solche Zeilen gelten als Zutatenname und werden als „nicht gefunden" abgelehnt – falsch gespeichert wird nichts. Die Prüfung auf doppelte Zutaten betrifft nur ein Aggregat, das ein Request vollständig schreibt; anders als bei Namen über Aggregate hinweg (ADR-S105-2) gibt es kein TOCTOU-Fenster, und die Meldung braucht die Zeile.

**Grenzen (vom User hingenommen):** Eine Basiseinheit aus mehreren Wörtern („kleine Dose") wird nicht erkannt. Brüche, Stückzahl ohne Einheit, Modifizierer und dieselbe Zutat mehrfach sind nicht möglich. US-607 löst das Zutatenfeld durch Zutaten je Schritt ab; diese ADR wird dann `Superseded`.

**Verworfen:**
- **Je Zutat eigene Felder für Menge, Einheit und Zutat** – beim Übertragen einer Vorlage drei Felder je Zeile statt einer Zeile; dafür ist US-607 mit Zerlegen beim Bestätigen jeder Zeile vorgesehen.
- **Zerlegen im Client** – zweite Implementierung der Grammatik, Drift zum Server (ADR-S090-1: Validierung server-only).
- **Breite Erkennung der Menge (auch Vorzeichen, Komma, Punkt am Anfang)** – lieferte nur passendere Meldungen für Eingaben, die niemand absichtlich macht, bei deutlich komplexerer Regel (User-Entscheidung).

**Addendum (S148) – Zeile nur aus Menge, Namensvergleich, Prüfreihenfolge der Zeile:**
- Steht nach der Menge kein Wort mehr („1"), fehlt die Zutat; die Zeile wird mit „Zutat fehlt." gemeldet (ADR-S051-2, Addendum S148).
- Namen (Punkt 4) vergleicht die DB mit `LOWER` auf beiden Seiten – dieselbe Funktion wie der Unique-Index auf `LOWER(name)` (ADR-S105-2). Damit trifft eine Zeile höchstens eine Zutat; ein Vergleich in .NET (`OrdinalIgnoreCase`) faltet anders und hielte etwa „µg" (Mikro-Zeichen) und „μg" (griechisches My) für gleich, die der Index als verschieden zulässt. Einheiten vergleicht der Server ohne Unterschied der Groß-/Kleinschreibung im Speicher: An ihnen hängt keine Eindeutigkeit.
- Eine Zeile wird in dieser Reihenfolge geprüft, die erste verletzte Regel gilt: Menge (Punkt 1) → Zutat vorhanden → Zutat gefunden → Einheit fehlt oder passt nicht → Zutat doppelt. Doppelt ist eine Zeile nur gegenüber einer früheren fehlerfreien Zeile – eine fehlerhafte Zeile zählt nicht als Zutat.
- Zwischen dem Nachschlagen der Zutaten und dem Speichern liegt keine Transaktion: Wird eine Zutat dazwischen soft-gelöscht, verweist das neue Rezept auf sie (der Fremdschlüssel bleibt gültig); wird sie umbenannt, nennt die Antwort den alten Namen. Bewusst hingenommen (User-Entscheidung): Einzelnutzer-Betrieb, kein Datenverlust; die Absicherung wäre Nachschlagen und Einfügen in einer Transaktion mit `FOR SHARE` auf die Zutatenzeilen.

---

### ADR-S135-3: Rezept-Feldregeln: Titel, Schritte, Prüfreihenfolge

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, arch:validation, db:constraint

**Entscheidung:**
- `title`: Pflicht, höchstens 100 Zeichen (normalisiert, ADR-S135-1). Eindeutig ohne Unterschied der Groß-/Kleinschreibung über den normalisierten Wert – durchgesetzt per funktionalem Unique-Index auf `LOWER(title)` (ADR-S105-2). Gespeichert wird die eingegebene Schreibweise (kein Auto-Capitalize, wie ADR-S051-3).
- `steps`: mindestens ein Schritt; `instruction` je Schritt Pflicht, höchstens 1000 Zeichen. Zeilenumbrüche in einer Anweisung werden durch die Normalisierung zu Leerzeichen. Die Nummer vergibt der Server aus der Listenposition (ADR-S027-1), lückenlos.
- Der Client schickt leere Schrittfelder nicht mit; der Server lehnt eine leere Anweisung trotzdem ab („Schritt-Anweisung darf nicht leer sein.") und hält die Regel so ohne den Client ein.
- Alle Feldprüfungen laufen gesammelt (ADR-S000-1); die Titel-Eindeutigkeit prüft erst der Insert, also nur, wenn alle übrigen Prüfungen bestanden sind.
- Meldungen zu Schritten keyen auf den Index in der **gesendeten** Liste; der Client ordnet sie dem Formularfeld zu, aus dem der Schritt stammt (leere Felder dazwischen werden nicht gesendet).

**Begründung:** 100 Zeichen fassen jeden realen Rezepttitel, 1000 Zeichen einen langen Schritt; beides verhindert Missbrauch und UI-Überlauf. Die Eindeutigkeit des Titels ist ein Cross-Entity-Constraint und gehört nach ADR-S105-2 in die DB – daraus folgt die Prüfreihenfolge. Ein Hinweis schon beim Verlassen des Titelfelds ist ein Akzeptanzkriterium der MVP-Stufe von US-602.

**Verworfen:** App-Layer-Prüfung des Titels vor den übrigen Prüfungen – TOCTOU (ADR-S105-2).

---

### ADR-S135-4: Rezeptformular ist eine Seite; Meldungen bleiben, Fokus und Nachfrage folgen festen Regeln

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, frontend:react

**Entscheidung:**
- „Rezept anlegen" ist eine eigene Seite mit eigener Adresse, kein Dialog. Nach dem Speichern zeigt die Anwendung die Detailansicht des neuen Rezepts.
- Alle Meldungen kommen vom Server und bleiben stehen, bis erneut gespeichert wird – auch wenn der Nutzer das betroffene Feld schon korrigiert hat.
- Fokus beim Öffnen: Titel. Nach „Schritt hinzufügen": das neue Schrittfeld. Nach einem Fehler: das erste fehlerhafte Feld in der Reihenfolge Titel → Zutatenfeld → Schritte.
- Am Zutatenfeld steht dauerhaft ein Hinweis zur Eingabeform – kein Platzhalter, der beim Tippen verschwindet.
- Abbrechen ohne Eingaben führt ohne Nachfrage zur Rezept-Liste. Mit Eingaben (ein Feld ist nach ADR-S135-1 nicht leer) erscheint die Nachfrage „Eingaben verwerfen?" mit „Verwerfen" und „Weiter bearbeiten"; beim Öffnen liegt der Fokus auf „Weiter bearbeiten". Escape und ein Klick neben die Nachfrage wirken wie „Weiter bearbeiten".
- Während des Speicherns sind „Speichern", „Abbrechen", die Felder, „Schritt hinzufügen" und das Absenden per Enter gesperrt. Ein Speicherergebnis, das erst nach dem Verlassen des Formulars eintrifft, löst keine Weiterleitung aus.

**Begründung:** Ein Rezept hat zu viele Felder für einen Dialog, am Handy erst recht; eine Seite lässt sich zudem direkt aufrufen. Die Meldungen zum Zutatenfeld betreffen mehrere Zeilen eines einzigen Feldes – verschwänden sie beim Tippen, gingen die zu noch nicht korrigierten Zeilen verloren. Der Fokus auf „Weiter bearbeiten" sorgt dafür, dass ein versehentliches Enter nichts verwirft; Escape und Klick daneben sind beiläufige Gesten und dürfen ebenso wenig Eingaben kosten.

**Verworfen:**
- **Dialog wie bei Zutaten** – zu klein für Titel, Zutatenfeld und mehrere Schritte.
- **Meldung beim Bearbeiten des Feldes ausblenden** – s. Begründung.
- **Escape = Verwerfen** – Datenverlust durch eine beiläufige Taste.

**Addendum (S148) – Meldungen am Zutatenfeld als Aufzählung:** Das Zutatenfeld zeigt alle Meldungen des Servers in dessen Reihenfolge (Zeilenreihenfolge, ADR-S135-2) als Aufzählung unter dem Hinweis – auch eine einzelne. Hinweis und Meldungen beschreiben das Feld gemeinsam. Grund: Mehrere fehlerhafte Zeilen werden gemeinsam gemeldet; die Aufzählung gruppiert sie sichtbar als Liste einzelner Zeilenbefunde (User-Entscheidung), und eine Form unabhängig von der Anzahl erspart einen zweiten Darstellungsweg. Die übrigen Felder zeigen weiterhin je Feld die erste Meldung.

---

### ADR-S135-5: Direktlinks: Rezepte ja, Zutaten nein

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, resource:ingredients, frontend:react

**Entscheidung:** Jedes Rezept hat eine eigene Adresse für seine Detailansicht, die sich direkt (Lesezeichen, neues Fenster, geteilter Link) aufrufen lässt; ebenso das Formular „Rezept anlegen". Eine unbekannte oder ungültige Kennung zeigt „Rezept nicht gefunden." mit dem Weg „Zur Rezept-Liste". Zutaten bekommen keine eigenen Adressen.

**Begründung:** Rezepte werden zum Kochen am Tablet oder Handy geöffnet – oft wieder dasselbe Rezept, daher lohnt das Lesezeichen. Zutaten haben keine eigene Ansicht; sie werden in der Zutaten-Liste gepflegt, eine Adresse je Zutat hätte kein Ziel.

**Verworfen:** Direktlinks für alle Entitäten – ohne Ansicht, auf die sie zeigen, nur Routing-Aufwand.

---

### ADR-S135-6: Verlassen des Rezeptformulars und Browserverlauf (MVP-Stufe von US-602)

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, frontend:react

**Entscheidung:**
- Wer das Formular mit Eingaben über die Navigationsleiste oder Browser-Zurück verlässt, bekommt dieselbe Nachfrage wie bei „Abbrechen". Browser-Zurück wird dafür im Formular abgefangen. Nach „Weiter bearbeiten" bleibt das Formular unter seiner eigenen Adresse geöffnet, und ein zweiter Versuch fragt wieder nach.
- Während des Speicherns sind auch Navigationsleiste und Browser-Zurück gesperrt.
- Verlauf: Speichern ersetzt das Formular im Verlauf durch die Detailansicht. Abbrechen ohne Eingaben und Verwerfen nach Abbrechen kehren zur Rezept-Liste zurück, ohne einen neuen Verlaufseintrag anzulegen. Wurde das Formular direkt geöffnet, ersetzt die Rezept-Liste das Formular. Zurück aus der Detailansicht oder der Liste führt damit nie ins Formular.

**Begründung:** Eingaben eines Rezepts sind teuer – die Nachfrage muss jeden Weg aus dem Formular abdecken, nicht nur „Abbrechen". Ein Formular im Verlauf hinter einem gespeicherten Rezept lädt zum Doppelt-Anlegen ein. Während des Speicherns wäre eine Nachfrage mit „Verwerfen" irreführend, weil das Rezept trotzdem entsteht.

**Verworfen:** `beforeunload`-Dialog des Browsers allein – greift nicht bei Navigation innerhalb der Anwendung und lässt keinen eigenen Text zu.

**Addendum (S151) – Sperre während des Speicherns nur mit Eingaben; ein abgefangener Versuch verfällt:** Gesperrt wird nur ein Formular mit Eingaben (ADR-S135-1). Ein leeres Formular lässt sich auch während des Speicherns sofort verlassen: Der Server lehnt es immer ab, es entsteht nichts, und die Begründung oben greift nicht (User-Entscheidung: ein leeres Formular verlässt man ohne Hindernisse). Ein Versuch, der während des Speicherns abgefangen wird, verfällt still; scheitert das Speichern, bleibt das Formular mit der Meldung stehen, ohne nachträgliche Nachfrage (Szenario „Ein während des Speicherns abgefangener Versuch fragt nach fehlgeschlagenem Speichern nicht nach").

---

### ADR-S142-1: Listen: Sortierung in der DB mit expliziter ICU-Collation `de-x-icu`

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, resource:ingredients, resource:planned-recipes, http:get, db:ef-core

**Entscheidung:** `GET /api/recipes`, `GET /api/ingredients` und `GET /api/planned-recipes` (nach dem Rezepttitel) sortieren in der Abfrage per `EF.Functions.Collate(<titel|name>, "de-x-icu")` – deutsches Locale; die Schreibweise entscheidet nur bei sonst gleichem Wort, dann klein vor groß (S142 gemessen: `brot, Brot, BROT, Brötchen`); ein Umlaut zählt wie sein Grundbuchstabe (Szenarien „Mehrere Rezepte erscheinen alphabetisch sortiert" und „Zutaten mit Umlaut oder Kleinbuchstaben erscheinen alphabetisch einsortiert"). Der Collation-Name lebt als eine Konstante, die alle Endpoints nutzen. Die beiden Rezept-Listen (`/api/recipes`, `/api/planned-recipes`) teilen zudem eine Abfrage für Sortierung und Projektion, damit ein Test mit trennscharfen Titeln die Collation für beide festhält. Aus demselben Grund teilen `GET /api/ingredients` und `GET /api/shopping-list` die Sortierung nach dem Zutatennamen (`IngredientQueries.OrderedByName`); die Einkaufsliste sortiert damit nach dem Namen ihrer Zutat. Das Frontend zeigt die gelieferte Reihenfolge unverändert und sortiert nicht selbst. Ausnahme ohne Collation: Den Bereich „Abgehakt" der Einkaufsliste ordnet der Client nach dem Abhak-Zeitpunkt (ADR-S164-1).

**Begründung:** Die DB-Default-Collation (`en_US.utf8`, Provider `libc`) sortiert auf dem musl-basierten `postgres:18-alpine` nach Bytes: `Brot, Zwiebelkuchen, apfelstrudel, Ölkuchen` (S142 an der Dev-DB per `psql` gemessen; mit `COLLATE "de-x-icu"` dort: `apfelstrudel, Brot, Ölkuchen, Zwiebelkuchen`). Der Testcontainer nutzt dasselbe Image (ADR-S105-1), die Collation verhält sich in Test und Prod gleich. Die Sortierung in der DB liefert zugleich die deterministische Reihenfolge, die der Collection-ETag voraussetzt (ADR-S084-1). Eine einzige Stelle sortiert – eine zweite Sortierung im Client könnte von der DB-Collation abweichen.

**Verworfen:**
- **Spalten-Collation per Migration** (`UseCollation("de-x-icu")` auf `title`) – Schema-Änderung, die jede Abfrage der Spalte betrifft, für eine einzige Sortierung.
- **Sortieren in .NET nach dem Laden** (`StringComparer.Create(de-DE, ignoreCase)`) – die Regel hinge an der ICU-Ausstattung des Server-Prozesses statt an der DB.
- **Sortieren im Frontend** (`Intl.Collator('de')`) – zweite Wahrheit neben dem Server, und der ETag bliebe ohne deterministische Server-Reihenfolge.

---

### ADR-S142-2: `GET /api/recipes/{id}`: xmin-ETag, 404 für unbekannt und ungültig, Detailseite lädt über die Adresse

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, http:get, http:404, http:etag, db:xmin, frontend:react

**Entscheidung:**
- `GET /api/recipes/{id:guid}` antwortet mit `200` und demselben Rezept-DTO wie der `201` beim Anlegen, dazu dem xmin der Rezeptzeile als `ETag` (ADR-S058-3). Ein `If-None-Match`, das diesem ETag gleicht, ergibt `304` ohne Body.
- Die generische Response-Middleware (ADR-S084-1) lässt eine Antwort, die bereits einen `ETag` trägt, unverändert: Single-Resource-Endpoints setzen ihren xmin-ETag selbst, die Middleware bildet den Content-Hash nur für die übrigen GET-200-Antworten.
- Unbekannte Kennung → `404` mit ProblemDetails; eine Kennung, die keine GUID ist, beantwortet schon die Route-Constraint mit `404`.
- Die Detailseite lädt das Rezept immer per GET über die Kennung aus ihrer Adresse – auch direkt nach dem Anlegen; es gibt keinen zweiten Ladeweg über Router-State. Jedes `404` zeigt „Rezept nicht gefunden." mit dem Weg „Zur Rezept-Liste" (ADR-S135-5).

**Begründung:** Der xmin-ETag ist die If-Match-Quelle für das spätere Ändern und Löschen eines Rezepts; ein Content-Hash auf der Einzelressource bräche die Kopplung an den Concurrency-Token (ADR-S058-3, dort verworfen). Ohne die Ausnahme in der Middleware würde ihr Content-Hash den xmin-ETag überschreiben. Ein Ladeweg statt zwei: Direktlink und Navigation nach dem Speichern verhalten sich gleich; der zusätzliche GET nach dem Anlegen ist der Preis.

**Verworfen:**
- **Content-Hash-ETag der Middleware auch für die Einzelressource** – einfacher, widerspricht aber ADR-S058-3 und hätte beim ersten mutierenden Rezept-Endpoint nachgezogen werden müssen.
- **Router-State aus dem POST als Anzeigequelle nach dem Anlegen** (bisheriger Stand) – zweiter Ladeweg, der beim Direktlink ohnehin nicht trägt.

---

### ADR-S144-1: `POST /api/recipes`: Meldungen eines Schritts keyen als `steps[i].instruction`

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, http:post, http:422, arch:validation

**Entscheidung:** Im 422-Body (ADR-S090-1) trägt eine Meldung zur Anweisung eines einzelnen Schritts den Key `steps[i].instruction` – `i` ist der 0-basierte Index in der **gesendeten** Liste (ADR-S135-3), der Rest der JSON-Pfad des Feldes im Request. Meldungen, die die Schrittliste als Ganzes betreffen („Rezept muss mindestens einen Schritt haben."), keyen auf `steps`; Titel und Zutatenfeld auf `title` und `ingredients`.

**Begründung:** ADR-S090-1 legt Keys als Request-Property-Namen fest; für ein Feld in einem Listenelement ist der JSON-Pfad die direkte Fortsetzung. Es ist dieselbe Form, die ASP.NET `ModelState` für verschachtelte Felder erzeugt (`Steps[1].Instruction`, hier in der camelCase-Schreibweise des Requests). Listenmeldung und Elementmeldung bleiben so unterscheidbar, und ein späteres zweites Feld je Schritt bekommt einen eigenen Key, ohne das Format zu ändern.

**Verworfen:**
- **`steps[i]`** – kürzer, aber mehrdeutig, sobald ein Schritt mehr als ein Feld hat.
- **Verschachteltes Objekt (`errors.steps = [null, ["…"]]`)** – bricht die flache Form `Feld → string[]` aus ADR-S090-1, die das Frontend und `Results.ValidationProblem` voraussetzen.

---

### ADR-S144-2: `POST /api/recipes`: fehlendes Property → 400, explizites `null` → wie leer (422)

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, http:post, http:400, http:422, arch:validation

**Entscheidung:** Jedes Property von `CreateRecipeDto` (`title`, `ingredients`, `steps`) trägt `[JsonRequired]`: Fehlt es im Body ganz, lehnt die Deserialisierung den Request mit `400` ab, bevor der Handler läuft. Ein explizites `null` als Wert gilt dagegen als leer und durchläuft die Feldprüfung – es endet als `422` mit derselben Pflichtmeldung wie ein leerer Wert (ADR-S051-2).

**Begründung:** Ohne Markierung bindet ein fehlendes Property `null`, und der Handler warf eine `NullReferenceException` (500). Ein fehlendes Property ist ein Strukturfehler des Requests – kein Feldinhalt, zu dem es eine Meldung am Formularfeld gäbe –, deshalb `400` statt `422`. `[JsonRequired]` fängt aber nur das Fehlen, nicht ein gesendetes `null`; dieses behandeln die Domänentypen ohnehin wie leer (`NonEmptyTrimmedString.Create(string?)`), wie schon beim Zutaten-Endpoint. Einheitlich für alle drei Properties, damit die Regel nicht je Feld verschieden ist. Innerhalb eines Schritts gilt sie nicht: Fehlt `instruction` in einem Schritt-Objekt, zählt das wie eine leere Anweisung (422, `steps[i].instruction`, ADR-S144-1) – `StepDto` ist zugleich Teil der Antwort, und die Meldung am Schritt sagt dem Client mehr als ein 400 ohne Feldbezug. Die Tests dazu haben kein treibendes Szenario (über das Formular nicht auslösbar) und fallen unter ADR-S106-3, Kategorie „Protokoll-/Infrastruktur-Mechanik": Sie sichern den Request-Vertrag der Grenze.

**Verworfen:**
- **Global `RespectNullableAnnotations` / `RespectRequiredConstructorParameters` in den JSON-Optionen** – wirkt auf jeden Endpoint und kippte beim Zutaten-Endpoint `name: null` von `422` auf `400`.
- **Fehlendes Property ebenfalls als `422` mit Pflichtmeldung** – bräuchte nullable DTO-Properties und Null-Behandlung je Feld im Handler; der Fall entsteht nur durch einen fehlerhaften Client, nicht durch eine Eingabe im Formular.

---

## Vormerkungen-Endpoints

### ADR-S153-1: Vormerkungen: Ressource über die Rezept-ID, Vormerken idempotent

**Status:** Accepted
**Tags:** scope:feature, resource:planned-recipes, http:put, http:delete, http:204

**Entscheidung:** Eine *Vormerkung* (Glossar) wird über die Rezept-ID adressiert, nicht über eine eigene ID: `GET /api/planned-recipes` listet die vorgemerkten Rezepte, `PUT /api/planned-recipes/{recipeId}` merkt vor, `DELETE /api/planned-recipes/{recipeId}` entfernt. Vormerken ist idempotent – ein schon vorgemerktes Rezept erneut vormerken antwortet `204` wie das erste Mal; symmetrisch zum Entfernen (ADR-S000-5). Ein Rezept ist damit höchstens einmal vorgemerkt. Vormerken und Entfernen verlangen kein `If-Match` – abweichend von ADR-S058-1: Sie setzen einen Zielzustand, statt einen gelesenen Stand zu ändern, und ein veralteter Stand ist hier gerade der Fall, der gelingen soll.

**Begründung:** Eine Vormerkung trägt im SKELETON keine Daten außer dem Rezept – sie ist Mengenzugehörigkeit. Der Umschalter in Rezept-Liste und Detailansicht (US-803) kann mit veralteter Anzeige ein schon vorgemerktes Rezept erneut vormerken (zweites Gerät, Doppeltipp); für den Nutzer ist das Ziel erreicht. Eine Ablehnung (`409`) müsste der Client ausdrücklich als Erfolg werten – ein Sonderzweig ohne Nutzen. Die Adressierung über die Rezept-ID verhindert zudem, dass ein Entfernen mit veralteter Eintrags-ID still eine andere, neu angelegte Vormerkung verfehlt.

**Verworfen:** *`POST` mit `409 Conflict` bei Doppel* – die Begründung „doppeltes Rezept ist eher ein Versehen“ trägt beim Umschalter nicht, der Doppel gar nicht erzeugen kann. *Eigene ID je Vormerkung* – unnötig ohne eigene Daten; mit Tag und Planungs-Portion (MVP-Stufe von US-803) neu zu bewerten, falls ein Rezept an mehreren Tagen vorgemerkt werden darf.

---

### ADR-S007-1: Vormerken: 422 (nicht 404) bei Rezept nicht gefunden

**Status:** Accepted
**Tags:** scope:feature, resource:planned-recipes, http:put, http:422, arch:validation

**Entscheidung:** `PUT /api/planned-recipes/{recipeId}` antwortet mit `422`, wenn das Rezept nicht existiert oder soft-deleted ist – nicht mit `404`. Der Request ist semantisch ungültig (ungültige `recipeId`), nicht "Ressource nicht gefunden". Konsistent mit Collect-all-Validation-Konvention für referenzielle Integrität.

---

## Einkaufsliste-Endpoints

### ADR-S154-2: Einkaufsliste: Übernehmen ersetzt die Liste, Gesamtmenge mit Plausibilitätsgrenze

**Status:** Accepted
**Tags:** scope:feature, arch:validation, arch:domain-type, db:constraint

**Entscheidung (SKELETON-Stufe von US-201, Szenarien in `features/shopping-lists.feature`):**
- **Übernehmen** (Button „Auf die Einkaufsliste“ auf der Vorgemerkt-Seite) liest die Vormerkungen auf dem Server zum Zeitpunkt des Klicks – der Client schickt keine Rezept-IDs – und ersetzt die Einkaufsliste vollständig. Findet es keine Vormerkung, wird die Liste leer. Die Vormerkungen bleiben unverändert.
- Die Einkaufsliste ist eine **Momentaufnahme**: Spätere Änderungen an Vormerkungen wirken erst beim nächsten Übernehmen.
- Je Zutat ein Eintrag mit der **Gesamtmenge** in der Basiseinheit; „ohne Menge“ zählt als 0, nur ohne Menge bleibt ohne Menge (ADR-S020-1). Gerechnet wird exakt dezimal; die Summe trägt die drei Nachkommastellen der Summanden.
- Die Gesamtmenge hat die **Plausibilitätsgrenze 99 999,999** (Spalte `numeric(8,3)`), nach ADR-S154-1. Überschreitet eine Summe sie, scheitert das Übernehmen; die bisherige Liste bleibt unverändert.

**Begründung der Grenze (vom User bestätigt):** Eine Einkaufsliste reicht typisch eine Woche, gelegentlich zwei; mehr als vier Wochen im Voraus wäre ein Fehler, für die Vergangenheit plant niemand. Größte realistische Gesamtmenge einer Zutat: ~10 kg (Kartoffeln; Mehl, wenn Brot gebacken wird), ~10 l (Milch), ~60 Stück (Eier); andere Einheiten (EL, Pck., Dose) höchstens ~50. Der größte Wert liegt damit bei etwa 10 000 in der Basiseinheit – über dem Maximum einer Rezeptmenge (9 999,999, `numeric(7,3)`, ADR-S135-2), deshalb die nächste Spaltengröße mit etwa zehnfachem Spielraum, der auch vier Wochen abdeckt.

**Begründung Ersetzen und Momentaufnahme:** Im SKELETON stehen auf der Liste nur Rezept-Zutaten, und es wird nicht festgehalten, aus welcher Vormerkung ein Eintrag stammt. Ergänzen statt Ersetzen würde beim zweiten Übernehmen die Mengen verdoppeln. Der Button steht auf der Vorgemerkt-Seite, weil die Einkaufsliste später auch eigene Artikel trägt (US-301/US-307) – dort soll man Artikel hinzufügen, nicht die Liste neu erstellen.

**Verworfen:**
- **Liste live aus den Vormerkungen berechnen** (ohne Button) – braucht einen Zeitpunkt, an dem Abgehaktes zurückgesetzt wird (Einkaufs-Zyklus); sonst bliebe in der nächsten Woche abgehakt, was letzte Woche gekauft wurde.
- **Beim Ersetzen die Haken behalten** – teurer, ohne Bedarf im SKELETON.
- **Gesamtmenge ohne Grenze** bzw. **wie die Rezeptmenge auf 9 999,999** – siehe ADR-S154-1 bzw. die Begründung oben: Ohne Grenze bleiben Logikfehler unsichtbar; mit 9 999,999 scheiterte das Übernehmen schon bei realistischen Wochenmengen.

### ADR-S154-3: Einkaufsliste: `POST /generate` ersetzt in einer Transaktion, ein Eintrag je Zutat per Primärschlüssel

**Status:** Accepted
**Tags:** scope:feature, http:post, http:204, http:get, db:constraint

**Entscheidung:**
- **Übernehmen** ist `POST /api/shopping-list/generate` ohne Body und antwortet `204`. Der Client lädt danach die Einkaufsliste neu und öffnet sie.
- **`GET /api/shopping-list`** liefert je Eintrag `{ name, quantity, unit }` – `quantity` und `unit` beide `null` ohne Menge (ADR-S020-1) –, sortiert in der Abfrage nach dem Namen der Zutat mit der Collation-Konstante aus ADR-S142-1.
- **Speicherung:** eine Tabelle der Einträge mit der Zutat-Id als Primärschlüssel (zugleich Fremdschlüssel) und der Gesamtmenge als `numeric(8,3)` (`NULL` = ohne Menge, ADR-S154-2). Name und Einheit kommen beim Lesen aus der Zutat.
- **Gesamtmenge in der Datenbank** *(abgelöst durch ADR-S166-2: Summe in C#, Einfügen über das EF-Modell)***:** Übernehmen summiert per `SUM` über `numeric` in einem `INSERT … SELECT … GROUP BY`. `SUM` überspringt `NULL` und liefert `NULL`, wenn alle Vorkommen `NULL` sind – genau die Regel von ADR-S020-1, ohne eigenen Zweig.
- **Ersetzen** (alle Einträge löschen, die neuen einfügen) läuft in **einer Transaktion**. Gleichzeitiges Übernehmen von zwei Geräten sichert der Primärschlüssel ab: Fügt das zweite eine Zutat ein, die das erste schon eingefügt hat, scheitert es am Primärschlüssel, wird zurückgerollt, und die Liste des ersten bleibt. Kein Anwendungszweig behandelt diesen Fall (ADR-S105-2).

**Begründung:** Die Route steht so in `docs/reference/skeleton-spec.md`. `204` statt der neuen Liste im Body: Die Einkaufsliste-Seite lädt ohnehin per `GET` mit Conditional Request (ADR-S084-3); eine zweite Darstellung der Liste in der POST-Antwort wäre eine zweite Quelle. Bei READ COMMITTED löscht eine zweite, gleichzeitige Transaktion die frisch eingefügten Zeilen der ersten nicht – ohne Eindeutigkeit in der DB stünde eine Zutat doppelt da. Der Primärschlüssel macht „ein Eintrag je Zutat" zur DB-Invariante, ohne Zweig, den nur ein Wettlauf erreicht.

**Grenze (vom User hingenommen):** Lesen zwei gleichzeitige Übernehmen völlig verschiedene Vormerkungen (dazwischen auf einem Gerät geändert), kollidiert kein Primärschlüssel, und die Liste enthält die Zutaten beider – ohne Doppel. Im SKELETON bleibt das zweite, gescheiterte Übernehmen ohne Meldung auf der Vorgemerkt-Seite (Kopf von `features/shopping-lists.feature`).

**Verworfen:**
- **Tabellensperre** (`LOCK TABLE … IN EXCLUSIVE MODE`) – beide Übernehmen gelängen nacheinander, aber das Weglassen der Sperre deckt kein Test auf.
- **Isolationsstufe SERIALIZABLE** – schlösse auch den Mischfall aus, ist aber eine weitere Einstellung, die kein Szenario prüft.

### ADR-S164-1: Einkaufsliste: Abhaken wirkt sofort, der zuletzt getippte Zustand gewinnt

**Status:** Accepted
**Tags:** scope:feature, frontend:react, http:put, arch:error-handling

**Entscheidung (SKELETON-Stufe von US-303, Szenarien in `features/shopping-lists-us-303.feature`):**
- Ein *Einkaufslisten-Eintrag* ist **Offen** oder **Abgehakt** (Glossar). Abhaken und Zurückholen setzen einen Zielzustand, adressiert über die Zutat (Primärschlüssel nach ADR-S154-3) – wie Vormerken ohne `If-Match` (ADR-S153-1): Ein veralteter Stand ist hier der Fall, der gelingen soll.
- **Optimistisch:** Die Kachel wandert sofort; der Client wartet nicht auf den Server, sperrt nichts und zeigt keinen Ladezustand. Eine Antwort lädt die Liste nicht so neu, dass eine noch ausstehende andere Änderung zurückspringt.
- **Der zuletzt getippte Zustand gewinnt:** Jede Anfrage trägt den Zeitpunkt des Tipps (Uhr des Geräts). Der Server speichert je Eintrag Zustand, Abhak-Zeitpunkt und Zeitpunkt der letzten Änderung und übernimmt eine Anfrage nur, wenn sie nicht älter ist als diese Änderung. Eine ältere verwirft er still und antwortet wie bei Erfolg – das Gerät zeigt bereits den neueren Zustand; eine Ablehnung müsste der Client ausdrücklich als Erfolg werten (Begründung wie ADR-S153-1).
- **Neuer Eintrag ohne Änderungszeitpunkt:** Übernehmen legt Einträge ohne Änderungszeitpunkt an; der erste Tipp gewinnt immer.
- **Reihenfolge:** Nach Namen sortiert nur der Server (ADR-S142-1) – über alle Einträge, offene wie abgehakte. Der Client teilt in die Bereiche auf; ein zurückgeholter Eintrag kehrt an seine Stelle in dieser Reihenfolge zurück. Den Bereich „Abgehakt" ordnet der Client nach dem Abhak-Zeitpunkt, jüngster zuerst; bei gleichem Zeitpunkt in der Reihenfolge des Servers.
- **Fehlschlag:** Scheitert eine Anfrage, bleibt das ohne Meldung und ohne Wiederholung; Neuladen zeigt den Stand des Servers.

**Begründung:** Im Laden ist der Empfang oft schlecht; Warten auf den Server wäre irritierend (User, Workshop US-303). Zeitstempel statt Ankunftsreihenfolge, weil zwei schnelle Tipps auf dieselbe Kachel (Vertipper korrigiert) als parallele Anfragen vertauscht ankommen können – sonst bliebe ein zurückgeholter Eintrag auf dem Server abgehakt und würde nach dem Neuladen vergessen. Der Vergleich nach Tipp-Zeitpunkt ist das Verfahren, das der Offline-Sync ohnehin braucht (ADR-S000-13: Client-Timestamp, der jüngere gewinnt), wenn gesammelte Tipps später nachgereicht werden – er lebt dort weiter. Ohne Änderungszeitpunkt für neue Einträge, weil sonst der Server einen Tipp kurz nach dem Übernehmen verwürfe, sobald die Uhr des Geräts gegenüber dem Server nachgeht – genau beim Vorrats-Check direkt nach dem Übernehmen. Das Ordnen nach Zeit im Client ist eine bewusste Ausnahme von ADR-S142-1 („das Frontend sortiert nicht selbst"): Beim sofortigen Wandern muss der Client ohnehin platzieren, und ein Zeitvergleich braucht keine Collation – die zweite Wahrheit, die ADR-S142-1 vermeidet, entsteht nicht.

**Grenzen (vom User hingenommen; Kopf der Feature-Datei):** Geht die Uhr eines Geräts nach, verliert sein später getippter Zustand gegen ein anderes Gerät. Ein Tipp, der noch läuft, während die Liste neu übernommen wird, kann den neuen Eintrag derselben Zutat abhaken.

**Verworfen:**
- **Erst mit der Antwort des Servers wandern** (wie der Umschalter in US-803) – irritierend im Laden, und ohne Empfang nicht bedienbar.
- **Anfragen je Eintrag im Client nacheinander senden** – sichert die Reihenfolge ebenso, entfällt aber mit dem Offline-Sync; der Zeitstempel bleibt.
- **Nicht bestätigte Anfragen merken und wiederholen** (Postausgang) – der Kern des Offline-Syncs, mit Fragen nach Auslöser und Speicher über ein Neuladen hinweg; gehört in den Workshop von US-306.
- **Server-Zeit als Änderungszeitpunkt beim Übernehmen** – siehe Begründung (nachgehende Geräte-Uhr).
- **Einsortieren nach Namen im Client** – zweite Sortierung neben der Collation des Servers (ADR-S142-1).

### ADR-S166-1: Einkaufsliste: Vertrag des Abhakens – `PUT …/items/{ingredientId}/check` mit Tipp-Zeitpunkt, immer `204`

**Status:** Accepted
**Tags:** scope:feature, http:put, http:204, http:get

**Entscheidung (Umsetzung von ADR-S164-1):**
- **Abhaken** ist `PUT /api/shopping-list/items/{ingredientId}/check` mit dem Body `{ "tappedAt": "<ISO-8601 mit Zeitzone>" }` – dem Zeitpunkt des Tipps nach der Uhr des Geräts. Die Route steht so in `docs/reference/skeleton-spec.md`; adressiert wird über die Zutat-Id, den Primärschlüssel des Eintrags (ADR-S154-3).
- **Antwort immer `204`:** übernommen, als älter verworfen (ADR-S164-1) oder ohne Eintrag zu dieser Zutat. Der Server unterscheidet die drei Fälle nicht – der Client wertet die Antwort nicht aus, und einen inzwischen durch Übernehmen ersetzten Eintrag führt die Feature-Datei als Grenze ohne spezifiziertes Verhalten.
- **Fehlt `tappedAt` im Body, antwortet der Server `400` und ändert nichts.** Ohne diese Prüfung bände das Model Binding den Default-Wert (Jahr 1) und hakte den Eintrag still mit einem falschen Zeitpunkt ab – ein Fehler des Aufrufers fiele nicht auf.
- **Speicherung:** Spalte `CheckedAt` (`timestamptz`, `NULL` = offen) – Zustand und Abhak-Zeitpunkt in einer Spalte wie `DeletedAt` (ADR-S000-6). Ob ein Tipp übernommen wird, entscheidet nicht `CheckedAt`, sondern der Zeitpunkt der letzten Änderung in einer eigenen Spalte – für Abhaken und Zurückholen gleich (ADR-S168-1).
- **`GET /api/shopping-list`** liefert je Eintrag `{ ingredientId, name, quantity, unit, checkedAt }` – `checkedAt` `null` für offene Einträge –, alle Einträge in der Reihenfolge von ADR-S142-1.

**Begründung:** Ein Zielzustand je Route (`check`/`uncheck`) statt eines Bodys mit Zustand, weil die Skeleton-Spec die Routen so festlegt. Der Tipp-Zeitpunkt reist im Body, weil der Server ihn speichert und vergleicht. Eine Existenzprüfung bräuchte eine zweite Abfrage und einen Zweig, dessen Ergebnis niemand liest.

**Verworfen:**
- **`404` bei unbekannter Zutat** (wie `DELETE /api/ingredients/{id}`, ADR-S000-5) – zweite Abfrage, und der Client würde den Fehler ohnehin verwerfen (ADR-S164-1, Fehlschlag ohne Meldung).
- **Eigene Spalte `IsChecked` neben dem Zeitpunkt** – zwei Spalten für eine Information, die auseinanderlaufen können.

### ADR-S166-2: Vormerken und Übernehmen über EF Core LINQ statt rohem SQL, Datenzugriff im Server

**Status:** Accepted
**Tags:** scope:cross-cutting, db:ef-core, db:constraint, arch:hexagonal

**Entscheidung:**
- **Vormerken** (`PUT /api/planned-recipes/{recipeId}`, ADR-S153-1) prüft, ob das Rezept schon vorgemerkt ist, und fügt sonst ein – per LINQ, ohne Fehlerbehandlung für den Wettlauf. Treffen zwei Vormerkungen desselben Rezepts im selben Moment ein, scheitert die zweite am Primärschlüssel und antwortet `500`; das Rezept ist trotzdem vorgemerkt.
- **Übernehmen** (ADR-S154-3) lädt in seiner Transaktion die Zutaten der vorgemerkten Rezepte per LINQ, summiert je Zutat in C# (ADR-S020-1: „ohne Menge“ zählt als 0, nur wenn alle Vorkommen ohne Menge sind, bleibt der Eintrag ohne Menge) und fügt die Einträge über das EF-Modell ein. Löst den Punkt „Gesamtmenge in der Datenbank“ von ADR-S154-3 ab; dessen übrige Punkte (Transaktion, Primärschlüssel je Zutat, Grenze aus ADR-S154-2 beim Einfügen) gelten weiter.
- **Ablage:** Dieser Datenzugriff liegt im Server-Projekt als `file static class` in der Endpoint-Datei, die ihn nutzt (Dependency Rule der C#-Guideline: nicht zwischen Endpoints geteilt), nicht in `mahl.Infrastructure` – dort stehen nach `architecture.md` (Projekt-Struktur) nur EF-Entities, `DbContext` und was Migrationen oder Tests von außen brauchen.

**Begründung:** `architecture.md` (Tech Stack, Datenbank) verlangt Queries über EF Core LINQ und keine PostgreSQL-spezifischen Features; `INSERT … ON CONFLICT` und `INSERT … SELECT … GROUP BY` verletzten beides, ohne dass eine ADR die Abweichung nannte. Die Anwendung hat wenige gleichzeitige Nutzer: Der Wettlauf beim Vormerken ist selten, und sein Verlierer schadet den Daten nicht – dasselbe Muster wie beim gleichzeitigen Übernehmen (ADR-S154-3, kein Anwendungszweig, der Primärschlüssel sichert ab). ADR-S105-2 regelt den „Verstoß ablehnen“-Fall mit `422`; idempotentes Vormerken mit `204` fällt nicht darunter. Die Summenregel wird sichtbarer C#-Code und damit vom Mutationstest erfasst, der nur das Server-Projekt mutiert.

**Verworfen:**
- **Einfügen und die Primärschlüssel-Verletzung fangen** (Muster aus ADR-S105-2) – brächte `PostgresException` und einen Postgres-Fehlercode in einen weiteren Endpoint, also Provider-Wissen in den Server.
- **Transaktion mit Sperre** (`SELECT … FOR UPDATE`) – die zweite Vormerkung würde warten statt scheitern, aber EF-LINQ kennt keine Zeilensperre; das bräuchte wieder rohes SQL. Eine Tabellensperre hat ADR-S154-3 schon verworfen.
- **Rohes SQL in `mahl.Infrastructure` behalten** – verletzt die Regel aus `architecture.md` und bleibt ohne Mutationstest.

### ADR-S166-3: Mutationstest umfasst das Server-Projekt; Infrastructure hält nur Modell und Plumbing

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, arch:hexagonal

**Entscheidung:**
- Stryker mutiert nur `mahl.Server` (Projektmodus, Start in `Server.Tests/`). `mahl.Infrastructure` wird nicht mutiert, ebenso wenig wie die schon ausgeschlossenen Dateien `MahlDbContext.cs` und `*DbType.cs`.
- Dafür enthält `mahl.Infrastructure` nur: EF-Entities (`DatabaseTypes/`), Migrationen (`Migrations/`), den `DbContext`, dessen Modellkonfiguration und Plumbing, das Migration, Backend-Tests oder E2E-Reset von außen brauchen. Logik, die Endpoints ausführen, gehört ins Server-Projekt (ADR-S166-2).
- Durchgesetzt mechanisch: `qa-check --layer backend` bricht ab, sobald in `Infrastructure/` eine `.cs`-Datei außerhalb von `DatabaseTypes/`, `Migrations/` und einer Allowlist liegt. Die Allowlist steht in `prozesscode/qa-check.py` und trägt den Grund je Datei.

**Begründung:** Ein Probelauf im Solution-Modus (S166) mutierte beide Projekte: In `Infrastructure` wurden 7 Mutanten getötet, 8 überlebten und einer blieb ohne Abdeckung – entfernte `ThrowIfNull`-Guards, äquivalente Mutanten (`ConfigureAwait(false)` → `true`, ein Schema-Zweig) und zwei Mutanten in der xmin-Modellkonfiguration. Für Letztere ist die Erklärung plausibel, aber ungeprüft: EF baut das Modell einmal je Prozess, und die Migration legt den Spaltentyp fest, sodass ein zur Laufzeit aktivierter Mutant nicht mehr wirkt. Keiner der Überlebenden zeigte eine Testlücke. Dem standen die doppelte Laufzeit (6:45 statt wenigen Minuten, die Suite läuft je Projekt einmal), neue Timeouts im Server-Code und ein Umbau von Wrapper und `qa-check` gegenüber. Der Mutationstest misst damit genau den Code mit Logik; ADR-S041-8 (Ziel 100 %) gilt für diesen Umfang. Die Strukturregel allein hatte schon einmal nicht gehalten – Datenzugriff mit Logik lag monatelang ungemessen in `Infrastructure` –, deshalb die mechanische Prüfung.

**Verworfen:**
- **Solution-Modus, beide Projekte mutieren** – siehe Probelauf: Kosten ohne gefundene Lücke; die Überlebenden wären per Suppression oder Ausschluss zu behandeln.
- **Nur die Grenze dokumentieren** – so kam die Logik nach `Infrastructure`; aufgefallen ist es erst nach Monaten.

### ADR-S168-1: Einkaufsliste: Zurückholen per `PUT …/items/{ingredientId}/uncheck`, eigene Spalte `ChangedAt` für den Vergleich

**Status:** Accepted
**Tags:** scope:feature, http:put, http:204, db:ef-core

**Entscheidung (Umsetzung von ADR-S164-1, ergänzt ADR-S166-1):**
- **Zurückholen** ist `PUT /api/shopping-list/items/{ingredientId}/uncheck` mit demselben Body `{ "tappedAt": "…" }` und denselben Antworten wie das Abhaken (ADR-S166-1): immer `204`, `400` ohne `tappedAt`.
- **Speicherung:** neue Spalte `ChangedAt` (`timestamptz`, `NULL` = noch nie getippt) – der Zeitpunkt der letzten übernommenen Änderung, gegen den ADR-S164-1 vergleicht. Abhaken und Zurückholen werden übernommen, wenn `ChangedAt` `NULL` oder nicht jünger als `tappedAt` ist; sie setzen `ChangedAt` auf `tappedAt`, Abhaken setzt dazu `CheckedAt` auf `tappedAt`, Zurückholen auf `NULL`. Übernehmen lässt beide Spalten aus.
- `GET` bleibt unverändert; `ChangedAt` ist nur für den Vergleich des Servers da.
- **Im Client** gilt als letzter Tipp auf eine Zutat der zuletzt erzeugte (Reihenfolge im Mutation-Cache von React Query), nicht der mit dem jüngsten Zeitpunkt: Nur eine Antwort auf diesen Tipp schreibt den Cache, und beendete Tipps bleiben bis zum Neuladen der Seite im Mutation-Cache (`gcTime: Infinity`, ein Eintrag je Tipp) – sonst gälte ein länger hängender älterer Tipp nach der Default-gcTime wieder als der letzte. Vom Server weicht das Gerät damit bis zum Neuladen nur ab, wenn die Uhr zwischen zwei Tipps rückwärts springt oder zwei Tipps denselben Zeitpunkt tragen und vertauscht ankommen (Kopf-Regel „Auch das Gerät zeigt den zuletzt getippten Zustand", vom User entschieden S168).

**Begründung:** ADR-S166-1 nutzte `CheckedAt` zugleich als Zeitpunkt der letzten Änderung, ausdrücklich nur, solange Abhaken die einzige Änderung ist. Zurückholen setzt `CheckedAt` auf `NULL`; ein danach eintreffender älterer Abhak-Tipp sähe dann einen „neuen" Eintrag und gewönne – genau der Vertipper-Fall, den ADR-S164-1 abdecken soll. ADR-S164-1 sieht die drei gespeicherten Größen (Zustand, Abhak-Zeitpunkt, letzte Änderung) bereits vor. Die zweite Spalte ist keine Doppelung im Sinne des verworfenen `IsChecked` (ADR-S166-1): Sie trägt eine eigene Information, die nach dem Zurückholen anders nicht mehr vorliegt.

**Verworfen:**
- **Zurückholen ohne Vergleich (immer übernehmen)** – ein verspäteter älterer Tipp könnte dann zwar nicht mehr gewinnen, ein verspätetes älteres Zurückholen aber ein neueres Abhaken überschreiben.
- **Im Client nach Tipp-Zeitpunkt vergleichen wie der Server** – zeigte bei rückwärts springender Uhr nicht den zuletzt getippten Zustand, sondern einen älteren.
- **`CheckedAt` beim Zurückholen behalten und Zustand anders kodieren** (z. B. negatives Vorzeichen, eigene Zustandsspalte) – führt die verworfene `IsChecked`-Doppelung oder eine Kodierung ein, die jeder Leser kennen muss.

---

## Datenbank & Persistenz

### ADR-S030-1: UUIDv7 für alle Primärschlüssel (serverside generiert)

**Status:** Accepted
**Tags:** scope:cross-cutting, db:uuid, db:ef-core

**Entscheidung:** Alle PKs sind `Guid` (UUIDv7, serverside generiert via `Guid.CreateVersion7()`). Keine client-seitigen IDs, keine `int`-Autoincrement-Schlüssel.

**Begründung:** Zeitlich sortierbar (monoton steigend), kein DB-Sequenz-Contention, ID-Generierung ohne DB-Roundtrip.

**Verworfen:** UUIDv4 – nicht sortierbar (Index-Fragmentierung). `int` – vorhersagbar (Security), Migrations-schwierig.

---

### ADR-S000-6: Soft-Delete: `DeletedAt` (timestamptz?) statt `IsDeleted` (bool)

**Status:** Accepted
**Tags:** scope:cross-cutting, db:soft-delete

**Entscheidung:** Soft-Delete wird via `DeletedAt`-Timestamp implementiert, nicht via `IsDeleted`-Bool.

**Begründung:** Enthält mehr Information (wann gelöscht?), ermöglicht Audit-Queries und automatisches Aufräumen.

---

## Domain-Typen & Sum-Types

### ADR-S018-1: Sum-Type-Design: private Subtypen, `Match<T>` als einzige Schnittstelle

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:sum-type, arch:domain-type

**Entscheidung:** Zwei erlaubte Varianten:

- **Variante A – verschachtelte `private` Subtypen:** Stärkste Kapselung. `private SumType() { }` verhindert jede externe Ableitung. Standard für Wert-Träger-Sum-Types (reine Zustandscontainer).
- **Variante B – `file`-scoped Subtypen + `private protected` Konstruktor:** Wenn alle Operationen als Extension Methods in derselben Datei geführt werden sollen. `private protected` statt `private`, weil top-level `file`-Records keinen privaten Basiskonstruktor aufrufen können.

Der Basistyp ist in beiden Varianten ein `closed record` (ADR-S161-1).

`Match<T>` ist immer die **einzige** öffentliche Schnittstelle für Consumer. **public** für Wert-Träger-Sum-Types (Mapping-Layer braucht Zugriff), **internal** für operationale Sum-Types.

Konvertierungsoperatoren: `implicit` wenn verlustfrei und reversibel, `explicit` wenn Information verloren geht.

**Verworfen:** Öffentliche Subtypen – keine Exhaustiveness-Garantie, externe Subtypen möglich.
**Verworfen:** `internal` Subtypen – gesamtes Assembly kann subtypen, keine strukturelle Garantie.

---

### ADR-S040-1: Dispatch per `switch` – über geschlossene Typen ohne `_`-Arm, über Enums mit `SumType.Unreachable<T>()`

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:sum-type, testing:stryker

**Entscheidung:**
1. `Match<T>` nutzt immer `switch`. Über einen `closed record` und über die Union `Result` (ADR-S161-1) **ohne** `_`-Arm – der Compiler prüft die Vollständigkeit, ein fehlender Fall ist CS8509. Über ein Enum **mit** `_ => SumType.Unreachable<T>()`, denn C# 15 kennt keine geschlossenen Enums: Ein Enum-Wert außerhalb der deklarierten Member ist zulässig. Der Helper liegt in `Server/Types/SumType.cs` – Stryker-Suppress einmal dort, nicht an jedem Arm.
2. Kein Ternary (`this is X u ? ... : ...`) – bei einer neuen Variante die in `Match<T>` vergessen wird, ruft Ternary still den falschen Arm auf; Switch wirft klar.
3. `[ExcludeFromCoverageGate]` auf `Match<T>` (und `Result.Switch`): Auch ohne `_`-Arm erzeugt der Compiler einen Ausweich-Zweig (`SwitchExpressionException`), den Coverlet als Branch zählt – bei `closed` unerreichbar, bei der Union nur über den leeren `default` erreichbar. Bei Enums trägt `SumType.Unreachable<T>()` das Attribut. `[ExcludeFromCodeCoverage]` scheidet aus, es nähme Stryker die Methode mit weg (ADR-S041-9, Addendum S132).
4. **S3060 pro Sum-Type-Datei unterdrücken (S091):** SonarAnalyzer S3060 feuert auf den `this switch`-Typ-Test in `Match<T>` (will polymorphen Dispatch, der hier nach Punkt 2 bewusst verworfen ist). Pro Sum-Type-Datei einen `[<pfad>]`-Block mit `dotnet_diagnostic.S3060.severity = none` in `.editorconfig` (Muster S091, analog zu S1118/MA0048). **Nicht** projektweit – S3060 hat außerhalb von Sum-Types legitime Treffer (Typ-Test-Verzweigung, die Polymorphie sein sollte).

**Verworfen:** Ternary – besser für Coverage, schlechter für Korrektheit bei Erweiterungen.
**Verworfen (S091):** Polymorpher Dispatch (abstrakte `Match<T>` je Subtyp, was S3060 will) – S3060-konform und suppression-frei, aber das Hinzufügen einer Variante ändert die `Match<T>`-Signatur und zwingt damit Edits in **jedem** bestehenden Subtyp-Override (O(N)); der zentrale Switch ist O(1) je neuer Variante. Der einmalige Setup-Preis (S3060-Suppression + `SumType.cs`) wiegt leichter als die wiederkehrende O(N)-Steuer.
**Verworfen (S161):** `_`-Arm auch über `closed`-Typen – hebt die Vollständigkeitsprüfung auf: Ein vergessener Fall fiele erst zur Laufzeit in `Unreachable` statt zur Compile-Zeit auf. Der Coverage-Preis des Ausweich-Zweigs ist mit Punkt 3 bezahlt.

---

### ADR-S018-2: Äquivalenter Mutant: `"Unreachable."` String in Sum-Type Match

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:sum-type, testing:stryker

**Entscheidung:** Der `"Unreachable."`-Zweig in Sum-Type `Match`-Methoden ist strukturell nie erreichbar. Stryker-String-Mutation auf diesem String ist ein äquivalenter Mutant. Exclusion per `// Stryker disable once String` direkt über der Zeile (Stryker.NET 4.x: Kategorie ohne Suffix „Mutation").

**Gilt für:** Genau eine Stelle – `SumType.Unreachable<T>()` in `Server/Types/SumType.cs`, die jeder `switch` über ein Enum als `_`-Arm aufruft (ADR-S040-1). Eigene `throw`-Arme mit eigener Suppression gibt es nicht.

---

### ADR-S035-1: S4581: `== default` statt `== Guid.Empty` für uninitialisierten Guid-Guard

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:domain-type, tooling:analyzer

**Entscheidung:** In Domain-Typen mit `readonly record struct` + `Guid`-Backing-Feld bleibt `_id == default` erlaubt und wird per `#pragma warning disable S4581` suppressiert. `default` signalisiert "strukturell uninitialisiert" – semantisch identisch mit `== Guid.Empty`, aber sprachlich präziser.

**Einschränkung:** Diese Suppression ist **nur** für uninitialisierten Value-Type-Guard erlaubt. S4581 an anderen Stellen muss evaluiert werden – dort kann es auf einen echten Bug hinweisen.

---

### ADR-S119-1: Parametrisierte Einschränkungen stehen im Constraint-Typ – Marker-Typ je Grenzwert

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:domain-type, arch:validation

**Entscheidung:** Eine parametrisierte Einschränkung (`max. N Zeichen` und Analoges) wird **Teil des Typs**, nicht eine Prüfung in der `Create()` des Domänentyps. Der Domänentyp trägt sie als Typ seines privaten Feldes:

```csharp
private readonly Bounded<NonEmptyNormalizedString, Max30> _value;
```

Bausteine in `Server/Types/`: `IStringConstraint<TSelf>` (CRTP mit `static abstract Create`), `IMaxLength` als Marker-Interface, die Träger `NonEmptyNormalizedString` (bis S146 `NonEmptyTrimmedString`, umbenannt mit der Normalisierung nach ADR-S135-1) und `Bounded<TInner, TMax>` und ein Marker-Typ **je Grenzwert** (`Max30`, `Max20`). Die Träger melden `StringViolation` (`Empty`, `TooLong`); der Domänentyp faltet das in seine Fehlerfälle auf (ADR-S051-2 bleibt unberührt; die Fälle gehören zum Konzept, nicht zum Feld – ADR-S120-1). Der Entwurf sah ursprünglich eine feinere Träger-Trennung vor, siehe nächster Absatz.

**Warum `NonEmptyTrimmedString` statt `NonEmpty<TrimmedString>` (S120):** Ursprünglich waren zwei orthogonale Träger vorgesehen – `TrimmedString` normalisiert, `NonEmpty<TInner>` prädiziert. Beim Umbau zeigte sich, dass diese Trennung einen **nicht killbaren Mutanten** erzeugt: Ein rein normalisierender Träger muss im JSON-`null`-Fall einen *Wert* liefern (`""`), und `""` aus `null` ist von `""` aus `""` nicht unterscheidbar – jeder Mutant, der die Null-Behandlung entfernt, wirkt sich nur bei `{"feld": null}` aus, wofür kein Szenario existiert. Im ungetrennten Träger fällt die Leer-Entscheidung dagegen im selben Schritt und kann einen **Fehler** zurückgeben, dessen Entfernung über HTTP sofort beobachtbar ist. Eine Suppression schied aus: Der Zweig ist erreichbar, das ist eine Testlücke und keine Unerreichbarkeit (ADR-S041-9 greift nicht). Die verworfene Trennung als Code – das Feld hieß damals `Bounded<NonEmpty<TrimmedString>, Max30>`:

```csharp
// ADR-S051-1: trimmen vor der Validierung, getrimmten Wert speichern – normalisiert nur,
// prädiziert nicht. Genau daher der nicht killbare Mutant: bei {"feld": null} liefert
// dieser Träger "" und kann keinen Fehler melden.
internal readonly record struct TrimmedString : IStringConstraint<TrimmedString>
{
    public static Result<TrimmedString, StringViolation> Create(string input) =>
        new TrimmedString(input?.Trim() ?? "");
}

internal readonly record struct NonEmpty<TInner> : IStringConstraint<NonEmpty<TInner>>
    where TInner : IStringConstraint<TInner>
{
    public static Result<NonEmpty<TInner>, StringViolation> Create(string input) =>
        TInner.Create(input).Bind<TInner, NonEmpty<TInner>, StringViolation>(inner =>
            inner.Value.Length == 0
                ? StringViolation.Empty
                : new NonEmpty<TInner>(inner));
}
```

Der Ertrag dieser Entscheidung bleibt davon unberührt – die Grenze steht weiterhin als Typ des privaten Feldes und ist nicht vergessbar. Betroffen ist nur die Träger-**Liste**.

**Erweiterungspfad:** Die Trennung wird nötig, sobald ein Feld **getrimmt werden muss, aber leer sein darf** (z.B. eine optionale Beschreibung). `NonEmptyTrimmedString` kann das nicht ausdrücken. Dann kommt `TrimmedString` hinzu und das betroffene Feld wird `Bounded<TrimmedString, MaxN>`; bestehende Felder können auf `Bounded<NonEmpty<TrimmedString>, MaxN>` nachziehen, sobald ein `null`-Szenario den Mutanten oben killbar macht. Der Schritt ist additiv, kein Umbau – die heutige Form ist deshalb vollständig für die heutigen Felder und nicht ein Zwischenstand (KISS: ein getrimmt-aber-leer-erlaubtes Feld existiert nicht).

Erneut geprüft und verworfen: das Prädikat im **Rohwert** von `NonEmpty<TInner>` messen (`IsNullOrWhiteSpace(input)` statt `inner.Value.Length == 0`) – killbar, koppelt den Träger aber verdeckt an „mein innerer Träger trimmt" und wäre mit einem anderen inneren Träger schlicht falsch, ohne dass der Compiler es merkt.

**Begründung:** Der Grenzwert ist damit nicht vergessbar – der Feldtyp deklariert ihn, und ein neuer Domänentyp kann ihn nicht stillschweigend auslassen. Das ist ein Mechanismus statt Lese-Disziplin (`docs/kaizen/principles.md`). Die Alternative sichert die Grenze nur über das je begrenztem Feld ohnehin geforderte „zu lang"-Szenario ab – bei einem **neuen** Domänentyp existiert dieses Szenario aber noch nicht, wenn die Zeile vergessen wird.

**Warum ein Marker-Typ je Grenzwert:** C# kennt keine const generics (`dotnet/csharplang#7508` ist seit 2023 Draft, in C# 15 nicht enthalten), also lässt sich `Bounded<…, 30>` nicht schreiben. Bemerkenswert für spätere Leser: Rust *hat* const generics, und `nutype` nutzt trotzdem Proc-Macro-Codegen statt typseitiger Komposition – das Ergonomieproblem ist keine C#-Schwäche und verschwindet nicht, wenn die Sprache nachzieht.

**Bekannte Kosten, bewusst getragen:** Eine Grenzwertänderung (30→40) heißt Marker umbenennen – der Grenzwert ist Typidentität – oder einen Marker je Feld führen (O(F)-Boilerplate). Die Violation muss durch alle Generic-Ebenen gereicht und am Domänentyp aufgefaltet werden. Gegenüber der Alternative entstehen in der umgesetzten Form drei Typen und ein Enum zusätzlich (`IStringConstraint`, `IMaxLength`, `Bounded`, `StringViolation`) plus ein Marker je Grenzwert.

**Verworfen:** `private const int MaxLength` im Domänentyp + Längenprüfung in dessen `Create()` – null neue Typen, Fehlerunterscheidung direkt am Ort der Prüfung, ein Token je Grenzwertänderung. Verworfen, weil die Prüfzeile opt-in und damit vergessbar bleibt.
**Verworfen:** `StringRule` als fluent Prädikat-Pipeline (`For(x).NonEmpty().MaxLength(30).Build()`) – jeder Schritt ist opt-in, ein vergessenes `.NonEmpty()` erlaubt still leere Werte; dieselbe Vergessbarkeit wie oben, ohne den Ertrag des Typs.
**Verworfen:** `CheckedString` als neutraler Träger allein für den `default(T)`-Guard – spart über vier Felder nur 8→6 Suppressions, zu dünn für einen eigenen Typ und ein eigenes Konzept.
**Verworfen:** NRT statt des `default(T)`-Guards – trägt nicht: `default(T)` null-initialisiert bei structs auch ein als non-nullable deklariertes Feld, ohne Compiler-Warnung.

---

### ADR-S119-2: Fehler-sammelnde Validierung als `Collect` – ein Overload je Arity

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:error-handling, arch:validation

**Entscheidung:** Collect-All-Validierung (ADR-S090-1: der 422-Body nennt alle Feldfehler gleichzeitig) läuft über einen Applicative-Kombinator `Collect` in `Server/ResultExtensions.cs`, mit **einem Overload je Stelligkeit**:

```csharp
internal static Result<TOut, IReadOnlyList<TError>> Collect<T1, T2, TOut, TError>(
    Result<T1, TError> first, Result<T2, TError> second, Func<T1, T2, TOut> combine);
// … analog für 3, 4, 5 Eingänge
```

`Collect` wertet seine Eingänge unabhängig aus und konkateniert deren Fehler. Anwendungsbeispiel: `coding-guideline-csharp.md`, Sektion „Kanonisches Beispiel".

**Begründung:** `Bind` kann strukturell nicht sammeln – es schließt beim ersten Fehler kurz. Sammeln ist ein Applicative, kein Monad. Ohne einen solchen Kombinator entsteht die Ersatzkonstruktion, die der Bestand zeigt (`IngredientsEndpoints.cs`): Fehler werden per `ErrorOrEmpty()` aus dem Ergebnis ausgepackt, parallel zur Kette in einer Liste gesammelt und am Ende per `MapError(_ => errors)` wieder eingeschleust. Das `_` verwirft den tatsächlichen Fehler des Fehlerkanals – der Kanal trägt die Information nicht mehr, und das Auspacken ist ein verkappter Zugriff am `Match` vorbei. Beides widerspricht der ROP-Pflicht (`csharp-rop.md`).

**Warum ein Overload je Arity:** Der Preis ist einmalige Boilerplate in **einer** Bibliotheksdatei; realistisch werden Arity 2 bis ~5 gebraucht (`Recipe` hat die meisten Felder). Die Aufrufer sind viele und bleiben lesbar.

**Verworfen:** Currying + ein einzelnes `Apply` (das kanonische `<*>`) – kommt mit **einer** Signatur für jede Arity aus und ist damit die einzige echte Alternative. Verlagert die Boilerplate aber vom einmaligen Bibliotheks-Code an jeden Aufrufort: handgecurriete Lambdas und ausgeschriebene `Func<,>`-Typen, weil C# verschachtelte Funktionstypen schlecht inferiert. Einmalige Kosten gegen dauerhafte eingetauscht.
**Verworfen:** LINQ-Query-Syntax (`from n in name from u in unit select …`) – eine Signatur, beliebige Arity, sehr lesbar, aber `SelectMany` ist monadisch und schließt beim ersten Fehler kurz. Query-Syntax kann grundsätzlich kein Applicative sein.
**Verworfen:** Tupel-Akkumulation (`r1.Zip(r2).Zip(r3)`) – die Tupel verschachteln sich zu `((a,b),c)`, und C# erlaubt keine Dekonstruktion in Lambda-Parameterlisten. Am Aufrufort unbrauchbar.
**Verworfen:** `params`-Array – verliert die Typen zur Compile-Zeit und damit den Zweck.

**Addendum (S144) – `CollectMany` und `CollectAll`:** Das Rezept (US-602) validiert eine Liste, deren Elemente je eigene Fehler tragen (jede leere Schritt-Anweisung wird gemeldet). Dafür kommen zwei Kombinatoren hinzu. `CollectMany` kombiniert zwei Eingänge, die selbst schon eine Fehler**liste** tragen (`Result<T, IReadOnlyList<TError>>`), und konkateniert diese; `CollectAll` sammelt eine Liste von `Result<T, TError>` zu allen Werten oder allen Fehlern (Traverse, Reihenfolge der Liste) – in einem Durchlauf (Builder für die Werte, Liste für die Fehler), linear in der Elementzahl: Die Schrittzahl ist unbegrenzt, eine Faltung über `CollectMany` kopierte je Element und wäre quadratisch. `CollectMany` trägt einen eigenen Namen statt eines weiteren `Collect`-Overloads: Bei gleicher Stelligkeit passte `TError = IReadOnlyList<…>` auch auf `Collect`, die Auswahl hinge an der Typinferenz. Der Grundsatz „ein Overload je Arity" bleibt für `Collect` bestehen.

### ADR-S120-1: Ein Validierungs-Fehlertyp je Domänentyp – feldagnostisch, Feldbezug an der Grenze

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:domain-type, arch:error-handling, arch:validation

**Entscheidung:** Jeder Domänentyp bekommt einen **eigenen** Fehlertyp, dessen Fälle die Fehlerfälle *seines Fachkonzepts* sind – nicht die des darunterliegenden Constraint-Typs und nicht die eines Feldes. `IngredientName.Create` liefert `Result<IngredientName, IngredientNameError>`, `Unit.Create` liefert `Result<Unit, UnitError>`. Der Fehlertyp trägt **keinen** Feldnamen; der Feldbezug entsteht an der API-Grenze, die statisch weiß, welches Feld sie gerade validiert:

```csharp
// Grenze – der akkumulierte Fehlertyp IST das Antwortformat (ADR-S090-1), keine Zwischenstufe.
internal readonly record struct FieldError(string Key, string Message);

ResultExtensions.Collect(
    IngredientName.Create(dto.Name).MapError(DescribeName),
    Unit.Create(dto.BaseUnit).MapError(DescribeBaseUnit),
    (name, unit) => (Name: name, BaseUnit: unit));
```

Ein geteilter Domänentyp (`Unit`, §2 Regel 2) bekommt **je Verwendungsstelle** eine eigene `Describe`-Zuordnung – die Rezept-Einheit später mit anderem Key und anderem Label. Der Typ bleibt einer.

**Präzisiert ADR-S119-1:** Dort heißt es, der Domänentyp falte `StringViolation` „in seine feldspezifischen Fehlerfälle (`NameEmpty`, `NameTooLong`)" auf. Die Faltung bleibt, ihr Ziel ist aber **konzept**-, nicht feldspezifisch (`IngredientNameError.Empty`). ADR-S051-2 (Fall → fester deutscher Text an der Grenze) bleibt unberührt.

**Folge für `IngredientValidationError`:** Der Typ verliert seine vier Feld×Prüfung-Fälle. Übrig bliebe `NameDuplicate` – ein Fehler, den kein Domänentyp erzeugen kann, weil er die Datenbank braucht und ohnehin erst nach der abgelehnten Insert-Operation entsteht (ADR-S111-2), also bereits an der Grenze. Ein Sum-Type mit genau einem Fall trägt nichts; der Duplikat-Fehler wird dort direkt zum `FieldError`, und der Typ entfällt.

**Begründung:** Regel 1 aus `coding-guideline-csharp.md` §2 verlangt, dass Constraint-Typen nicht in Signaturen stehen. Gäbe der Domänentyp `StringViolation` direkt zurück, müsste jeder Aufrufer wissen, was `Empty` *für dieses Konzept* bedeutet, und der absehbare Wechsel `Unit`: string → Enum (Fehlerfälle dann `Unknown` statt `Empty`/`TooLong`) bräche jede Aufrufstelle statt einer Datei. Ein eigener Fehlertyp je Konzept hält diesen Wechsel lokal.

**Bekannte Kosten, bewusst getragen:** ein zusätzlicher kleiner Typ je Domänentyp, und die Meldungstexte werden je Verwendungsstelle eines geteilten Typs erneut zugeordnet (Duplikation genau dann, wenn zwei Felder Label und Text teilen).

**Verworfen:** Domänentyp reicht `StringViolation` durch – null neue Typen, der Domänentyp schrumpft auf drei Zeilen. Verworfen wegen des Regel-1-Lecks oben: er hat dann keine eigene Aussage mehr, sondern ist ein Alias auf seinen Constraint-Stack.
**Verworfen:** ein Violation-Typ **je Prüfung** mit Feld-Payload (`NonEmpty(field)`, `MaxLength(field, max)`) – ergäbe die kompakteste Grenze, einen Template-Renderer plus Override-Tabelle statt eines Match je Fall. Verworfen aus zwei unabhängigen Gründen. (1) Ein geteilter Domänentyp kennt seine Verwendungsstelle nicht; der Feldname müsste als Parameter in `Create(field, input)` – damit kennt die Domäne das Request-Format, und ein Tippfehler im Feldnamen kompiliert klaglos. (2) Nicht jeder `Create`-Aufrufer kommt von einem Request: der Read-Pfad DB-Zeile → Domain (heute umgangen, siehe ADR-S108-1), Seeding, Import. Für die gibt es keinen sinnvollen Feldnamen, und ein zweiter Overload ohne `field` hebt die Garantie des Parameters wieder auf.
**Verworfen:** `IngredientValidationError` als Zwischenstufe beibehalten, mit dem neuen Fehlertyp davor – übersetzt dieselbe Information dreimal (`StringViolation` → `UnitError` → `IngredientValidationError` → Text), ohne Gegenwert gegenüber der ersten verworfenen Variante.

---

### ADR-S144-5: „Mindestens ein Element" als Constraint-Typ `NonEmptyImmutableArray<T>`

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:domain-type, arch:validation

**Entscheidung:** Eine Liste, die mindestens ein Element haben muss, ist der Constraint-Typ `NonEmptyImmutableArray<T>` in `Server/Types` (neben `NonEmptyTrimmedString`). `Create(ImmutableArray<T>)` liefert `Result<NonEmptyImmutableArray<T>, ListViolation>`; `ListViolation { Empty }` ist feldagnostisch wie `StringViolation`, Feld und Meldungstext ordnet die API-Grenze zu (ADR-S120-1). `Map` erhält die Nicht-Leere ohne erneute Prüfung. Ein Domänentyp, der „mindestens eins" fordert, nimmt diesen Typ – erster Verwender: `Recipe` (Zutaten, Schritte; ADR-S135-2, ADR-S135-3).

**Begründung:** Vorher prüfte nur der Endpoint die Leere, und `Recipe.Create` nahm leere Listen an – der Typ erlaubte ein Rezept ohne Schritt (coding-guideline-csharp.md, illegale Zustände nicht darstellbar). Ein `Result` aus `Recipe.Create` hätte die Regel ebenfalls in die Domäne gebracht, käme aber erst nach der Titelprüfung zum Zug und schlösse kurz; als Constraint-Typ wird die Liste an der Grenze gebildet und ihr Fehler mit den übrigen Feldfehlern gesammelt (ADR-S119-2).

**Verworfen:**
- **Prüfung nur an der Grenze** (Stand vor dieser ADR) – einfacher, aber die Invariante steht nicht im Typ.
- **`Result<Recipe, RecipeError>` aus `Recipe.Create`** – s. Begründung: kein Sammeln mit den Feldfehlern.

### ADR-S150-1: Sum-Types werden C#-15-Unions statt handgerollter Typen über `SumType.cs`

**Status:** Superseded by ADR-S161-1 (die Union trägt nur „Wert oder Fehler" und ersetzt OneOf; Sum-Types mit eigenen Fällen werden `closed record`)
**Tags:** scope:cross-cutting, arch:sum-type

**Entscheidung:** Die handgerollten Sum-Types (`Server/Types/SumType.cs`, Dispatch nach ADR-S040-1) werden durch Union-Typen aus C# 15 (.NET 11) abgelöst. Zwei Formen, nach den Fall-Typen gewählt:
- **Fälle aus Referenztypen:** native Deklaration `union X(A, B);`.
- **Ein Fall ist ein Werttyp** (die Domänentypen sind `readonly record struct`, siehe [Immutability](../guidelines/coding-guideline-csharp.md#CGC-immutability)): eigener Typ mit Union-Attribut und dem nicht-boxenden Zugriffsmuster (`HasValue`, `TryGetValue`), nicht die native Deklaration.

ADR-S040-1 gilt, solange ein Typ noch über `SumType.cs` läuft; ist der letzte umgestellt, wird sie `Superseded`.

**Begründung:** Der Compiler prüft bei Unions die Vollständigkeit eines `switch` selbst; die `_ => SumType.Unreachable<T>()`-Arme samt Stryker-Suppression und Coverage-Ausschluss (ADR-S040-1, ADR-S018-2) entfallen damit. .NET 11 ist seit 10.11.2026 allgemein verfügbar, C# 15 ist dort Standard-Sprachversion, Union-Typen gehören zum Lieferumfang (geprüft: devblogs.microsoft.com/dotnet/announcing-dotnet-11). Eine native Union speichert ihren Wert als `object?` und boxt Werttypen; Bibliotheken können das mit `HasValue`/`TryGetValue` umgehen, der Compiler matcht dann ohne Boxing (geprüft: devblogs.microsoft.com/dotnet/csharp-15-union-types, Stand Preview 2 – ob unverändert zur GA, ungeprüft). Daher die zweite Form für Werttyp-Fälle.

**Verworfen:**
- **Bei `SumType.cs` bleiben** – hält die Unreachable-Arme und ihre Suppressionen dauerhaft im Code, die der Compiler jetzt selbst überflüssig macht.
- **Native `union` auch für Werttyp-Fälle** – boxt bei jeder Zuweisung; die Domänentypen sind ausdrücklich Structs, um Heap-Allokation zu vermeiden.

### ADR-S161-1: „Wert oder Fehler" ist die native Union `Result<T, TError>`, Sum-Types mit eigenen Fällen sind `closed record`

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:sum-type, arch:error-handling, tooling:dependencies

**Entscheidung:**
- **„Wert oder Fehler"** – das Ergebnis einer Operation, die fehlschlagen kann – ist `Result<T, TError>` in `Server/Types/Result.cs`, eine native C#-15-Union aus vorhandenen Typen: `union Result<T, TError>(T, TError)`. Sie ersetzt das Paket OneOf. Jeder Fall konvertiert implizit in die Union, auch ein Fall vom Interface-Typ (`IResult`) und beide Zweige eines Ternary mit Zieltyp. Zugriff nur über `Match`/`Switch` und die Kombinatoren in `ResultExtensions` ([ROP](../guidelines/csharp-rop.md#ROP-allgemein)). Beide Typparameter tragen `notnull`; ohne meldet der Compiler am `switch` CS8655, weil ein ungebundener Typparameter `null` sein kann.
- **Sum-Types mit eigenen Fällen** (`Quantity`) bleiben Records mit privaten Subtypen nach ADR-S018-1; der Basistyp wird `closed`. `Match` kommt ohne `_`-Arm aus, ein vergessener Fall ist der Compile-Fehler CS8509 (ADR-S040-1).
- **Bewusst akzeptiert:** Die Union speichert ihren Wert als `object?` und boxt Werttyp-Fälle – die Domänentypen sind `readonly record struct`, jedes erfolgreiche `Create` allokiert also einmal. Und `default(Result<…>)` ist leer; ein `switch` darauf wirft `SwitchExpressionException`. Über die Fall-Konvertierungen entsteht kein leerer Wert; den Ausweich-Zweig dafür trägt allein `Match`/`Switch`, aus der Coverage genommen (ADR-S040-1).

**Begründung:** Ziel bleibt, die Domäne korrekt abzubilden und ungültige Zustände auszuschließen; darin sind Union und `closed record` gleich stark – beide lassen den Compiler die Vollständigkeit prüfen. Für „Wert oder Fehler" kostet die Union keine Abhängigkeit und keinen Code außer `Match`/`Switch`; OneOf zu behalten hieße, eine Bibliothek für etwas zu führen, das die Sprache jetzt selbst kann, und der Umbau würde mit dem Code nur größer. Für eigene Fälle bringt die Union gegenüber dem `closed record` nichts und trüge zusätzlich den leeren Standardwert und das Boxing. Die Allokation je Ergebnis ist nicht gemessen; ein Request allokiert für DB-Zugriff und JSON ohnehin ein Vielfaches.

Die Prämisse von ADR-S150-1, mit Unions entfielen Unreachable-Arm *und* Coverage-Ausschluss, trug nur zur Hälfte: Der Compiler erzeugt für jeden `switch` über eine Union oder einen `closed`-Typ einen Ausweich-Zweig, den Coverlet zählt (geprüft: Coverage-Lauf ohne Attribut). Der Ausschluss bleibt deshalb an `Match`; entfallen sind die `_`-Arme.

**Verworfen:**
- **OneOf behalten** – s. Begründung.
- **Eigener Result-Typ mit Union-Attribut und nicht-boxendem Zugriff** (`HasValue`/`TryGetValue`, die zweite Form aus ADR-S150-1) – vermeidet nur die Allokation, kostet dafür eigenen Zugriffscode und öffentliche Konstruktoren je Fall.
- **Native `union` für Sum-Types mit eigenen Fällen** (erste Form aus ADR-S150-1) – leerer Standardwert und Boxing ohne Gewinn an Korrektheit gegenüber `closed record`.

---

## Querschnittliche Fehlerbehandlung (Frontend)

### ADR-S056-1: Service-Layer + Custom Hooks + match()-Pflicht

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react, frontend:typescript, frontend:hooks, arch:error-handling

**Entscheidung:** Drei-Schichten-Muster für alle Backend-Aufrufe:

```
Service-Funktion   →  ResultAsync<T, DomainError>    (Fehler explizit im Typ)
Custom Hook        →  MutationState<T, DomainError>  (Discriminated Union)
Komponente         →  match() mit Pflichtfeldern      (Compile-Fehler bei fehlendem Fall)
QueryCache.onError →  Toast                          (Netzwerk/500 ohne Boilerplate)
```

**Enforcement:** `match()` nutzt Mapped Types – `{ [K in TError['kind']]: ... }`. Fehlt ein Fall im übergebenen Objekt → Compile-Fehler. Gilt für Fehler-Unions, Success-Unions und äußere Zustände (idle/pending/success/error). Details: `docs/guidelines/coding-guideline-typescript.md` Abschnitt 4b.

**Implementierungsdetail:** Domain-Fehler (`Err`) reisen als Rückgabewert durch React Querys Success-Pfad – kein `throw` für erwartete Fehler. Der generische Wrapper `useResultMutation<TData, TError, TVariables>` kapselt React Query vollständig; Custom Hooks reduzieren sich auf eine Zeile.

**Allgemeine Fehler** (Netzwerk, 5xx) werfen nativ und werden von `QueryCache.onError` zentral als Toast angezeigt – Komponenten sehen nur domänenspezifische Fehler.

**Verworfen:**
- Plain Promise allein: Fehlerfall unsichtbar im Typ, kein Enforcement möglich
- F# + Fable + Elmish: Agenten schreiben diesen Stack zu unzuverlässig – Versions-Drift zwischen Fable 2/3/4, Interop-Halluzinationen, schwache Fehlerdiagnose bei Fable-Compiler-Fehlern

---

### ADR-S054-1: Fehler-Kategorien: drei Typen, globaler HTTP-Interceptor

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react, arch:error-handling

**Entscheidung:** Das Frontend unterscheidet genau drei Fehler-Kategorien. Alle werden global im HTTP-Interceptor behandelt – kein per-Endpoint-Code für technische Fehler.

| Kategorie | Auslöser | Verhalten |
|-----------|----------|-----------|
| Netzwerkfehler | `TypeError` (kein Response) + HTTP 504 | Toast: „Server nicht erreichbar. Bitte Verbindung prüfen." |
| Serverfehler | HTTP 500, 502, 503 | Toast: „Ein unerwarteter Fehler ist aufgetreten." |
| Auth-Fehler | HTTP 401, 403 | Kein Toast – Redirect zur Login-Seite + Rückkehr-URL |

4xx (außer 401/403) sind Business-Fehler – werden per-Komponente behandelt, nicht global.

504 fällt unter Netzwerkfehler (Semantik: Server hat die Anfrage nie verarbeitet), nicht unter Serverfehler.

**Verworfen:** Per-Endpoint-Texte für technische Fehler – nicht skalierbar, kein UX-Mehrwert.

---

### ADR-S054-2: Toast: nicht-blockierend, ~5 Sekunden Auto-Dismiss

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react, arch:error-handling

**Entscheidung:** Technische Fehler erscheinen als Toast (nicht-blockierend, oben rechts), auto-dismiss nach ~5s.

**Verworfen:** Modal – zu aggressiv für transiente Fehler. Banner – sinnvoll erst für anhaltende Fehler (Offline-Modus, V1-Scope).

---

### ADR-S054-3: Console.error Format

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:typescript, arch:error-handling

**Entscheidung:** `[API Error] METHOD /path | Status: NNN | TraceId: xxx`

Beispiel: `[API Error] POST /api/ingredients | Status: 500 | TraceId: 00-abc123...`

URL (inkl. Pfad- und Query-Parameter) wird geloggt. Request-Body wird **nicht** geloggt – Security-Konvention, auch wenn aktuelle Daten nicht sensibel sind. TraceId aus `ProblemDetails.traceId` ist der Verbindungspunkt zum Backend-Log.

---

### ADR-S054-4: Kein automatisches Retry

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react, arch:error-handling

**Entscheidung:** Der Interceptor unternimmt keinen automatischen Retry. Manueller Retry-Button im Toast: V1-Scope.

**Begründung:** Retry bei nicht-idempotenten Operationen (POST, DELETE) riskiert Duplikate oder Doppellöschungen. Komplexität überwiegt Nutzen für Single-User-App.

---

### ADR-S054-5: Draft-Saving-Prinzip: per Feature, nicht global

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react

**Entscheidung:** Formulare mit nicht-trivialem Eingabeaufwand speichern ihren Zustand in `localStorage` – pro Feature implementiert, nicht im globalen Interceptor.

**Begründung:** Der Interceptor kennt keinen Formular-Zustand. Draft-Saving ist eine Feature-Entscheidung.

**Trigger im Gherkin-Workshop:** Schritt 1 fragt explizit: „Hat diese Story Formulare mit nicht-trivialem Eingabeaufwand? → Falls ja: Draft-Saving-Szenario einplanen."

---

### ADR-S054-6: ProblemDetails: Standard für Exceptions, `errorCode` für Domain-Fehler

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:error-handling, http:problem-details

**Entscheidung:**
- Unbehandelte Exceptions → Standard-ProblemDetails (ASP.NET Core Default). Kein `errorCode`, kein `detail`.
- Behandelte Domain-Fehler → Standard-ProblemDetails erweitert um `errorCode` (maschinenlesbar) + `detail` (menschenlesbar, deutsch):

```json
{
  "type": "...",
  "title": "...",
  "status": 409,
  "detail": "Eine Zutat mit dem Namen 'Tomaten' existiert bereits.",
  "errorCode": "INGREDIENT_DUPLICATE",
  "traceId": "00-abc123..."
}
```

**Begründung `errorCode`:** Frontend brancht zuverlässig ohne Text zu parsen. `detail` ist änderbar, `errorCode` ist API-Vertrag.

---

### ADR-S054-7: Backend-Logging: Applikationslogs und Access Logs getrennt

**Status:** Accepted
**Tags:** scope:cross-cutting, arch:error-handling

**Entscheidung:** Applikationslogs (Exceptions, Domain-Events, TraceIds) und Access Logs (HTTP-Requests) sind getrennte Concerns. Access Logs in Produktion auf `Warning`+ gedrosselt.

**Scope:** Serilog und Produktions-Log-Infrastruktur sind kein MVP-Scope. Development: Console-Output von ASP.NET Core reicht. TraceId ist der zentrale Debug-Pfad (Frontend `console.error` → Backend-Log).

---

## Frontend & TypeScript

### ADR-S001-1: Frontend-Framework: React 18+ mit Material UI (MD3)

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react, frontend:typescript, tooling:dependencies

**Entscheidung:** React 18+ mit MUI v9 (Material Design 3). Ursprünglich v7 (S001), in S067 bewusst auf **v9** angehoben (kein v8; Alignment mit MUI X, „Foundations"-Release ohne Design-Redesign, MD3-Support bleibt); Slots-API (`slotProps`/`slots` statt deprecatetem `PaperProps`) ist Teil dieses Stands.

**Begründung:** MUI bietet vollständigen MD3-Support (stabil). Offline-Support (US-306) ist MVP – React-Ökosystem überlegen (Workbox, React Query). Mutation Testing mit Stryker-JS etabliert.

**Verworfen:** Blazor WebAssembly. Vue 3 + Vuetify. Svelte – kein MUI-Äquivalent (Svelte Material UI implementiert MD2, nicht MD3); Svelte 5 Runes sind explizit mutationsbasiert, Immutability-Kernprinzip würde gegen das Framework laufen.

---

### ADR-S003-1: TypeScript ROP-Bibliothek: `neverthrow`

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:typescript, tooling:dependencies

**Entscheidung:** `neverthrow`. API: `.andThen()`, `.match()`. 1M+ wöchentliche npm-Downloads, beste Community-Dokumentation.

**Risiko:** Maintenance verlangsamt sich (viele offene PRs). Bevorzugter Nachfolger: `@praha/byethrow` (serialisierbare Results, API-nah).

**Verworfen:** `effect` – Komplexität und Bundle-Größe übersteigen den Scope. `fp-ts` – akademisch, steile Lernkurve.

---

### ADR-S000-7: Einheiten-Konvention: Frontend normalisiert auf Basiseinheit

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:typescript, arch:validation

**Entscheidung:** Das Frontend normalisiert Mengenangaben auf metrische Basiseinheiten (Gewicht → g, Volumen → ml) vor dem API-Aufruf. Das Backend empfängt und speichert **immer** die Basiseinheit. Nicht-metrische Einheiten (EL, TL, Stück, Prise etc.) werden als Freitext gespeichert, unverändert.

**Begründung:** US-902 (Einheiten-Management mit Umrechnungsfaktoren) ist MVP. Bis dahin einfachste Lösung ohne Backend-Logik.

---

### ADR-S067-1: Einkaufsliste UX-Referenz: Bring!

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:react

**Entscheidung:** Die Einkaufsliste orientiert sich am UX-Muster von Bring! – Kachel-Layout mit Icon (Strichzeichnung) und zweizeiligem Text (Name inkl. Modifizierer + Menge). Dieses Designprinzip gilt ab SKELETON, nicht erst ab V1.

**Begründung:** Bring! ist im Familienshopping-Kontext etabliert und auf Touch-Geräten gut bedienbar. US-304 (Visuelle Darstellung & Varianten) wurde aufgelöst, weil das Layout kein Feature-Increment ist, sondern ein Designprinzip – die Kachel-Entscheidung fällt einmalig und ist kein eigenständiges Implementierungsticket.

---


### ADR-S112-4: Domänenregeln setzt das Backend durch; Frontend-Brands sind nominal

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:typescript, arch:validation, story:us-306

**Kontext/Problem:** `coding-guideline-typescript.md` §2 verlangte Branded Types mit **validierender** Factory (Beispiel `makeRecipeId` mit Nicht-leer-Prüfung). Der Code geht seit S083 einen anderen Weg: `formNoValidate` am Speichern-Button schaltet die Browser-Durchsetzung ab, damit die Server-Meldungen sichtbar bleiben (`IngredientsPage.tsx`); durchgesetzt wird allein in `IngredientsEndpoints.ToDomain` (ADR-S051-3). Die Guideline hätte den nächsten Umsetzer also in eine zweite Regel-Durchsetzung im Frontend geführt. Zugleich trugen die Frontend-Domänentypen (`Ingredient`, `NewIngredient`) vier nackte `string`-Felder, obwohl §2 Kapselung fordert – die Guideline wurde in beide Richtungen nicht befolgt.

**Entscheidung:** Die Guideline wird **angepasst statt kommentiert**. §2 beschreibt Brands ab jetzt als rein **nominal** (Vergabe an der API-Grenze, keine Regelprüfung); der neue **§4c** trägt die Validierungs-Regel samt Ausnahme für Bereiche, in denen Zustandsänderungen ohne erreichbares Backend entgegengenommen werden. Die operative Regel steht dort, nicht hier.

**Begründung:** Eine Guideline, deren Beispiel dem gelebten Code widerspricht, ist die Fehlerquelle – eine ADR, die bloß die Abweichung erklärt, würde sie dauerhaft konservieren. Nominale Brands kosten fast nichts und tragen trotzdem: `restoreIngredient(id, name, baseUnit)` reiht drei gleichartige Strings aneinander, der Compiler fängt Vertauscher ohne einen einzigen Test. Die Offline-Ausnahme folgt nicht aus Bequemlichkeit, sondern aus der Abwesenheit des Servers.

**Verworfen:** Validierende Factories im Frontend als Normalfall – sie duplizieren ADR-S051-3, und E2E deckt Drift in Richtung Lockerung nicht auf: Ein Szenario müsste genau das freigewordene Wertband ausüben, sonst bleibt die zu strenge Frontend-Regel unbemerkt.

**Umfang zum Zeitpunkt der Entscheidung:** Einzig offline-schreibfähiger Bereich ist die Einkaufsliste (US-306, MVP; `docs/stories/szenario_3_einkauf.md`: „Alle Lese- und Schreiboperationen funktionieren offline"). §4c nennt diese Zuordnung bewusst **nicht**, weil sie sich mit dem Funktionsumfang ändert – dort steht das Kriterium, hier der Stand.

**Grenze / offen:** In der Offline-Ausnahme liegen Regeln zwangsläufig doppelt vor. Wie die Duplikate gegen Drift gesichert werden – geteiltes Artefakt, Vertragstest oder bewusst getragenes Restrisiko bei minimalem Regelsatz – ist **offen** und mit US-306 zu entscheiden. Die Richtwerte in §4c (Cache-Größenordnung, LOC-Budget) sind ungeprüfte Anhaltspunkte, keine beschlossenen Grenzen.

---

### ADR-S000-8: Bildformat: WEBP (nicht JPG), Format-Erkennung via Magic Bytes

**Status:** Accepted
**Tags:** scope:feature, resource:recipes, frontend:typescript

**Entscheidung:** Server konvertiert hochgeladene Bilder serverseitig zu WEBP. Pfadkonvention: `/uploads/recipe-sources/{recipeId}/original.webp` (deterministisch aus Recipe-ID ableitbar). Format-Erkennung via Magic Bytes – kein expliziter `Content-Type` oder Typ-Parameter im Request nötig.

**Verworfen:** `original.jpg` – WEBP bietet signifikant bessere Kompression bei gleicher Qualität. Expliziter Typ-Parameter – Client/Server-Inkonsistenz wenn Client falschen Typ angibt.

---

## Test-Tooling & Stryker

### ADR-S041-8: Mutation Testing Ziel: 100%

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker

**Entscheidung:** Ziel ist 100% Mutation Score. Strukturell unerreichbarer Code (z.B. `_ => throw` in Sum-Type-Switch-Default) wird mit begründeten Suppressions behandelt, nicht mit gesenktem Zielwert. Die Praxis hat gezeigt, dass 100% realistisch erreichbar ist.

---

### ADR-S092-1: Stryker Mutation-Level „Standard" beibehalten (nicht auf Advanced anheben)

**Status:** Superseded by ADR-S148-1 (der Revisit-Trigger trat ein: an `PadRight` hätte erst ein String-Method-Mutant eine echte Lücke gezeigt)
**Tags:** scope:cross-cutting, testing:stryker, tooling:build

**Entscheidung:** Das Stryker-Mutation-Level bleibt auf „Standard" (Default) – es wird nicht auf Advanced angehoben. Advanced ist das einzige höhere Level mit zusätzlichen Mutator-Kategorien: Regex, Math Methods, **String Methods**. „Complete" ist laut Stryker.NET-Doku **deckungsgleich mit Advanced** (verifiziert S092: die Level-Tabelle listet keine Complete-exklusiven Mutationen, nur die Beschreibung „all possible mutations") – die einzige relevante Schwelle ist also Standard → Advanced.

**Begründung:**
1. **Der Anlass schließt den Blindspot nicht:** String-Method-Mutationen (z.B. `Trim()`) sind erst ab Advanced aktiv. Der einzige Advanced-Mutant für `input?.Trim()` ist `Trim() → ""` – er macht jeden Wert leer und wird vom Happy-Path-Test trivial getötet. Trim-*Korrektheit* (Whitespace wird entfernt, getrimmter Wert gespeichert) pinnt damit **kein** Mutation-Level, sondern nur ein szenariogetriebener Verhaltenstest auf den gespeicherten/zurückgegebenen Wert.
2. **Advanced verteuert das 100%-Gate (ADR-S041-8):** mehr Mutanten, mehr *äquivalente* Mutanten → mehr begründete Suppressions + Triage, langsamere Läufe – ohne proportionalen Korrektheitsgewinn, da die hochwertigen Verhaltensweisen (Trim, Casing, URL) ohnehin szenariogetrieben gepinnt werden.
3. **Standard ist der Upstream-Default** (einfachere Baseline).

**Revisit-Trigger:** Advanced neu bewerten, sobald regex-/string-method-schwerer Code entsteht – konkret die `sourceUrl`-Validierung (Regex) oder die Duplikat-Erkennung „abweichende Schreibweise" (falls via `.ToUpper()`/`.ToLower()` statt `StringComparer.OrdinalIgnoreCase`). Dann ist der Nutzen an einem konkreten Codepfad messbar.

**Verworfen:** Jetzt auf Advanced anheben – Gate-Mehraufwand ohne aktuellen Nutzen; schließt den Trim-Blindspot nicht (s.o.). (Complete ist keine separate Option, da laut Doku ≡ Advanced.)

---

### ADR-S148-1: Stryker Backend: Mutation-Level „Complete"

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, tooling:build

**Entscheidung:** `stryker-config.json` setzt `"mutation-level": "Complete"`. Damit laufen zusätzlich zu Standard die Mutatoren der Stufe Advanced (String-Methoden, Math, Regex) und alle, die Stryker.NET künftig nur unter Complete führt. Ersetzt ADR-S092-1.

**Begründung:**
1. **Eine echte Lücke, die nur ein String-Method-Mutant zeigt:** `QuantityAmount.Create` (US-602 run-10) füllt Nachkommastellen mit `PadRight` auf. Unter Standard entstand an `PadRight`, `TrimStart` und `TrimEnd` kein Mutant; der Score stand bei 100 %, obwohl „1,5 g Mehl" ungetestet war. Die Gegenprobe – `PadRight` durch `PadLeft` ersetzt – speicherte 1,005 und ließ alle 47 Tests von `RecipesEndpointsTests` grün. Gefunden hat das ein Reviewer, nicht Stryker. Das Gegenargument aus ADR-S092-1 (der einzige Advanced-Mutant an `Trim()` sei trivial tötbar) gilt für `PadRight ↔ PadLeft` und `TrimStart ↔ TrimEnd` nicht: Beide liefern auf vielen Eingaben dasselbe und fallen nur mit gezielten Beispielen auf.
2. **Die Kosten sind gemessen klein:** Je ein voller Backend-Lauf auf demselben Stand (S148): Standard 198 Mutanten in 115 s, Advanced 215 in 122 s, Complete 215 in 123 s – alle getötet, kein äquivalenter Mutant. Hinzu kamen 6 String-Method- und 12 Collection-Expression-Mutanten.
3. **Complete statt Advanced:** Auf dem heutigen Code sind beide Mutantenmengen identisch (Diff der Mutator-Listen beider Reports), also gleich teuer. Complete nimmt künftige Mutatoren ohne erneute Entscheidung mit; erzeugt einer davon äquivalente Mutanten, greift die bestehende Survivor-Regel (Suppression mit ADR oder Einzelfall-Freigabe, ADR-S041-8).

**Geltungsbereich:** Nur Stryker.NET (Backend). StrykerJS kennt keine Mutationsstufen.

**Verworfen:**
- **Standard beibehalten** (ADR-S092-1) – lässt die gemessene Lücke stehen; der Mehraufwand, mit dem ADR-S092-1 begründet war, trat in der Messung nicht auf.
- **Advanced** – heute gleichwertig, müsste aber bei jedem neuen Complete-Mutator neu entschieden werden.

---

### ADR-S148-2: Code einer Übergangsregel bekommt die volle Testtiefe

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, testing:e2e, arch:testing

**Entscheidung:** Code, der eine Übergangsregel umsetzt – seine Ablösung ist fest eingeplant, etwa der Zerleger der Zutatenzeilen (ADR-S135-2, abgelöst durch US-607) –, unterliegt denselben Gates wie jeder Produktionscode: Coverage-Schwelle, Mutation 100 %, Tests je Schicht. Es gibt keine Markierung „Übergangscode" und keine reduzierte Tiefe.

**Begründung (User-Entscheidung nach Erhebung):**
1. **Gemessen:** Der Zerleger der Zutatenzeilen hat nach drei Läufen (US-602 run-7, run-10, run-11) 73 Testfälle – Backend 35, E2E 29, Frontend 9 (Theory-Zeilen und parametrisierte Fälle einzeln gezählt).
2. **Was mit der Ablösung entfällt, ist nicht abgrenzbar:** US-607 zerlegt weiterhin Zeilen, nur beim Bestätigen jeder Zeile statt beim Speichern; Grammatik, Mengenregeln und Meldungen bleiben voraussichtlich zum Teil. Ein Teil der Tests trägt also über die Ablösung hinaus.
3. **Eine Ausnahme kostet Verwaltung:** Markierung, Ablaufregel und die Prüfung, ob Code noch „Übergang" ist, bei unklarem Ertrag – und eine geringere Tiefe hätte genau die Fälle offen gelassen, die die Reviews dieser Läufe gefunden haben.

**Verworfen:**
- **Reduzierte Tiefe für Übergangscode** (z. B. nur E2E, kein Mutationstest) – s. Begründung 2 und 3.
- **Erst mit US-607 entscheiden** – die Zahlen ändern sich bis dahin kaum; offen bliebe nur, was ohnehin nicht abgrenzbar ist.

---

### ADR-S041-9: Defensive Guards: kein Test, Stryker disable mit Begründung

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, arch:domain-type

**Entscheidung:** Guards wie parameterloser Konstruktor (`throw`) und `default(T)`-Property-Guards schützen gegen Sprachmissbrauch (Framework-Magie, versehentliches `new T()`). Sie sind strukturell unerreichbar. Kein Test. `// Stryker disable once` mit expliziter Begründung: `"Guard against language/framework misuse – unreachable via external interfaces"`.

**Kategorien:** Parameterloser Ctor: `Statement,String`. `default(T)` NullCoalescing-Guard (z.B. `_value ?? throw ...`): `NullCoalescing,String`. Equality-Guard (z.B. `_id == default`): `Equality,String`. Die `String`-Kategorie ist jeweils zusätzlich nötig weil Stryker auch den Exception-Meldungstext mutiert. Ist der Equality-Guard als Ternär formuliert (`_id == default ? throw new InvalidOperationException("…") : _id` – die kanonische Form für `Guid`), erzeugt Stryker zusätzlich einen `Conditional`-Mutanten → `Equality,String,Conditional`.

**Addendum (S132) – dieselben Guards brauchen auch einen Coverage-Ausschluss.** Die Entscheidung regelte nur Stryker; das 100-%-Branch-Gate hätte an jedem Guard angeschlagen, fiel aber nicht auf, weil es seit S089 aus war (ADR-S089-1). Regel: Jeder Guard dieser ADR trägt zusätzlich `[ExcludeFromCoverageGate("…(ADR-S041-9)")]` direkt am Member – dieselbe Begründung wie die Stryker-Direktive darüber. Gilt ebenso für zwei verwandte Fälle:
- **Unerreichbarer Default-Arm** (`SumType.Unreachable`, Enum-`switch` mit `_`-Arm, ADR-S040-1).
- **Erreichbar, aber über HTTP nicht deterministisch herstellbar** – Zweige, die nur ein Race zwischen zwei Requests öffnet (Parallel-Restore, ADR-S111-1). Das ist die Kategorie, die der Code-Kommentar am Restore schon „analog ADR-S041-9" nannte.

**Granularität:** coverlet schließt nur ganze Methoden, Klassen oder Dateien aus, keine Zeilen. Liegt der unerreichbare Zweig neben getesteter Logik, wird er in eine eigene Methode ausgelagert, wo das sauber trennt (Speichern samt Nebenläufigkeits-Ausweg beim Restore). Wo das nicht geht – eine Null-Prüfung bleibt beim Aufrufer ein Zweig –, fällt die ganze Methode heraus; die getestete Logik darin bleibt über Integrationstests und Stryker gedeckt, zählt aber nicht mehr zur Coverage. Das ist der Preis, und er gehört im Kommentar über dem Attribut benannt.

**Warum ein eigenes Attribut statt `[ExcludeFromCodeCoverage]`:** Stryker.NET verwirft Mutanten in Membern mit `[ExcludeFromCodeCoverage]` (Status `Ignored`, „Removed by exclude from code coverage filter"; S132 gemessen: 18 Mutanten, darunter getestete Meldungstexte und die 409/422-Entscheidung) – und die Stryker-Konfiguration bietet laut Doku keinen Schalter dagegen. Ein Methoden-Ausschluss hätte getestete Logik damit still aus **beiden** Netzen genommen. `ExcludeFromCoverageGateAttribute` (`Server/Types/`) kennt nur coverlet (`--coverlet-exclude-by-attribute` in `dotnet-test.py`); Mutations-Ausschlüsse bleiben zeilengenau bei `// Stryker disable`. Mit dem Wechsel prüfte Stryker auf `IngredientsEndpoints.cs` 65 statt 50 Mutanten, alle getötet. Die Attribut-Datei selbst steht in Strykers `mutate`-Ausschlüssen (reine Metadaten, zur Laufzeit nie instanziiert) und fällt darüber auch aus der Coverage.
Das gilt auch für ADR-S040-1 Punkt 3: `Match<T>` bekommt, sobald es einen gibt, `[ExcludeFromCoverageGate]`, nicht `[ExcludeFromCodeCoverage]`.

---

### ADR-S136-1: Endpoint-Metadaten: Stryker disable statt Test; Gruppen-Routen als `""`

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker

**Entscheidung:**
- **Metadaten ohne Verhaltenswirkung** an Endpoint-Definitionen (z.B. `group.WithTags("…")`) werden
  unterdrückt: `Statement,String`, die Begründung im Kommentar nennt diese ADR.
- **Die Route des Gruppen-Stamms wird als `""` geschrieben, nicht als `"/"`** (`group.MapGet("", …)`).
  Für Aufrufe ohne abschließenden Schrägstrich sind beide gleich. `"/"` mutiert Stryker zu `""` – ein
  äquivalenter Mutant, der eine Suppression erzwang. `""` mutiert es zu `"Stryker was here!"`, und den
  tötet jeder Test des Endpoints. Gemessen S136 an `IngredientsEndpoints.cs`: beide Mutanten getötet,
  65 → 67 geprüfte Mutanten, 100 %, alle Backend-Tests grün; zwei Suppressionen entfallen.

**Begründung:** Metadaten haben über HTTP keinen beobachtbaren Unterschied, ein Test könnte nur sie
selbst prüfen. Die Klasse kehrt mit jeder neuen Endpoint-Gruppe wieder – eine Freigabe je Einzelfall
wäre Verwaltung ohne Erkenntnis. Einzelfälle außerhalb solcher Klassen brauchen keine ADR, sondern die
Freigabe des Users mit Vermerk im Kommentar ([Welcher Survivor bekommt welche Reaktion?](../process/tdd-process.md#TDD-survivor-entscheidung)).

**Verworfen:** Tests gegen das OpenAPI-Dokument – prüfen Metadaten, kein Nutzerverhalten, und wären
Code ohne treibendes Szenario. Route `"/"` mit Suppression – unnötig, seit `""` den Mutanten tötbar macht.

---

### ADR-S000-9: Stryker `additional-timeout`: 15000ms (statt Default 5000ms)

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, testing:integration-test

**Entscheidung:** `additional-timeout: 15000` in `stryker.conf.json`.

**Begründung:** Bei Partial-Runs (`--mutate Domain/Foo.cs`) traten Timeout-Mutanten auf, die keine echten Kills waren. Strykers Timeout-Formel `baseline × 1.5 + additional-timeout` liefert bei kurzer Partial-Run-Baseline (~15s) nur ~27.5s. Integration-Tests mit WebApplicationFactory-Start + DB-Verbindung haben variable Laufzeiten. 15000ms erhöht den Puffer auf ~32.5s ohne Auswirkung bei echten Infinite-Loop-Mutations.

---

### ADR-S000-10: Stryker `coverage-analysis: "off"` für Integration-Tests

**Status:** Superseded by ADR-S137-2 (ohne Container-Start je Testlauf ist `perTest` schneller)
**Tags:** scope:cross-cutting, testing:stryker, testing:integration-test

**Entscheidung:** `coverage-analysis: "off"` in `stryker-config.json`.

**Begründung (gemessen mit Stryker.NET 5.0.0, MTP-Runner, Container-Start je Testlauf):** `perTest` filtert zwar nachweislich (je Mutant liefen genau die abdeckenden Tests), war aber langsamer: `off` 116–121 s, `perTest` 181–188 s (je drei Läufe). Die Abdeckungserfassung kostete 64–70 s, die Mutantenphase blieb bei rund 100 s, weil jeder Mutantenlauf rund 9 s feste Kosten trug – davon 4,8–5 s Container-Start und 0,5 s Migrationen.

---

### ADR-S137-2: Test-Datenbank: Container überdauert den Lauf, Datenbank je Lauf aus Vorlage; Stryker `perTest`

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:integration-test, testing:stryker

**Entscheidung:** `PostgresContainerFixture` startet den Postgres-Container mit `WithReuse(true)` und gibt ihn nicht frei – er läuft nach dem Testlauf weiter und wird beim nächsten wiederverwendet. Darin:
- **Vorlage je DDL-Stand:** Datenbank `mahl_tpl_<Kennung>`, einmal per `MigrateAsync` angelegt – unter einem Bau-Namen, erst nach erfolgreicher Migration umbenannt, damit ein Abbruch keine halb migrierte Vorlage hinterlässt. Die Kennung ist ein Hash über die MVIDs der Assemblies, die das DDL bestimmen: Infrastructure (Migrationen), EF Core Relational und der Npgsql-Provider (SQL-Generierung). Eine MVID wechselt mit jedem inhaltlich geänderten Build bzw. Paket-Update (deterministischer Build) – auch wenn eine bestehende Migration nachträglich angepasst wird, was `MigrateAsync` auf einer schon migrierten Datenbank übersähe. Änderungen in Infrastructure ohne Schemabezug erzeugen ebenfalls eine neue Vorlage; das kostet einmal rund 0,5 s.
- **Datenbank je Testlauf:** `CREATE DATABASE mahl_run_<Guid> TEMPLATE <Vorlage>`, beim Dispose gelöscht. Parallele Testläufe (Stryker: bis zu zehn) teilen sich so nie Daten.
- **Besitz und Aufräumen:** Jeder Lauf hält für seine ganze Dauer auf einer eigenen Sitzung ein Advisory-Lock auf den Namen seiner Datenbank. Der nächste Lauf löscht eine fremde Lauf-Datenbank nur, wenn er dieses Lock bekommt – also ihr Besitzerprozess nicht mehr lebt (Abbruch, Stryker-Timeout). Ein Lauf am Breakpoint bleibt damit unangetastet, egal wie lange. Vorlagen eines anderen Stands und liegengebliebene Bau-Vorlagen werden gelöscht. Ein zweites Advisory-Lock serialisiert Anlegen und dieses Aufräumen über parallele Läufe. Advisory-Locks gelten je Datenbank, alle Sitzungen nehmen sie deshalb in `postgres`.
- **Stryker:** `coverage-analysis: "perTest"`.

Innerhalb eines Laufs gilt weiter ADR-S105-1: ein Schema, jeder Test setzt seine Daten zurück.

**Begründung (gemessen, je drei Läufe):** Eine volle Backend-Suite läuft in 3,8–4,4 s statt ~9 s, ein einzelner Datenbank-Test in 1,6–2,9 s statt 6,8–7,7 s – das zählt in jeder Red-Green-Runde. Stryker (86 Mutanten): `off` 51–58 s statt 116–121 s; `perTest` 40–51 s (vier Läufe). Ohne die festen Kosten je Mutant überwiegt der Gewinn von `perTest` (je Mutant nur die abdeckenden Tests) die Abdeckungserfassung (12 s), und er wächst mit der Suite.

Gegenproben:
- **Kills sind echt:** Je Mutant töten im neuen Aufbau exakt dieselben Tests wie im alten mit eigenem Container je Lauf (alle 131 Mutanten verglichen). Ein Infrastrukturfehler sähe in Stryker wie ein Kill aus; „weiterhin 86/86" allein hätte das nicht ausgeschlossen. Ein absichtlich eingebauter, nicht geprüfter Header erscheint unter voller Parallelität als *Survived*.
- **Besitz:** Ein Lauf lässt die Datenbank eines parallel laufenden Prozesses und eine gesperrte stehen und löscht eine ungesperrte.
- **Vorlage:** Eine geänderte Infrastructure-Assembly erzeugt eine neue Vorlage und entfernt die alte; die unveränderte trifft wieder dieselbe Kennung.

**Grenzen:**
- Die Wiederverwendung ist in Testcontainers als experimentell gekennzeichnet und schaltet dessen automatisches Aufräumen ab: Der Container läuft weiter, bis er von Hand entfernt wird ([Test-Container zurücksetzen](../process/dev-workflow.md#DEV-test-container)). Eine Änderung an Image oder `config/postgres.env` ergibt einen neuen Container; der alte bleibt liegen.
- Startet beim ersten Lauf ohne laufenden Container mehr als ein Prozess gleichzeitig, ist das Verhalten nicht dokumentiert; Stryker startet den Erstlauf allein.
- Der Container läuft dauerhaft mit Superuser `postgres`/`postgres`. Sein Port ist deshalb an `127.0.0.1` gebunden statt an alle Schnittstellen (Docker-Standard) – unter WSL mit `networkingMode=mirrored` wäre er sonst im lokalen Netz sichtbar. Testcontainers bietet dafür keine eigene Option; gesetzt wird die Bindung per `WithCreateParameterModifier`, und weil der Wiederverwendungs-Hash diesen Modifier nicht erfasst, trägt das Label `bind=localhost` die Bindung in den Hash.

**Verworfen:**
- **Container wiederverwenden, aber je Lauf migrieren statt aus Vorlage kopieren** – einfacher (keine Vorlage, keine Kennung), kostet aber je Lauf rund 0,5 s Migration (gemessen), bei einem einzelnen Test grob ein Viertel der Laufzeit.
- **`WithReuse` ohne eigene Datenbank je Lauf** – parallele Stryker-Läufe teilten eine Datenbank und löschten sich gegenseitig die Testdaten; zudem bliebe ein veraltetes Schema stehen.
- **Postgres aus `docker-compose.yml` statt Testcontainer** – Tests hingen vom Zustand der Entwicklungsumgebung ab.
- **Mehrere Collections mit Container-Pool** (Ausblick in ADR-S105-1) – löst Parallelität innerhalb eines Laufs, nicht die Kosten je Lauf. Mit der Vorlage ginge Parallelität innerhalb eines Laufs ohnehin billiger: eine Datenbank je Collection statt eines Containers.

---

### ADR-S000-11: TestWebApplicationFactory: InMemoryDatabaseRoot für DB-Sichtbarkeit über Context-Grenzen

**Status:** Superseded by ADR-S105-1 (Integrationstests laufen gegen Testcontainers-Postgres, der InMemory-Provider entfällt)
**Tags:** scope:cross-cutting, testing:integration-test, db:ef-core

**Entscheidung:** `TestWebApplicationFactory` verwendet `InMemoryDatabaseRoot _dbRoot = new()` und übergibt es als zweites Argument an `UseInMemoryDatabase(_dbName, _dbRoot)`. `_dbName` ist eine per-Instanz eindeutige GUID (statt Guid.NewGuid() im Lambda).

**Begründung:** Der ursprüngliche Ansatz (`Guid.NewGuid()` im Options-Lambda + `UseInternalServiceProvider`) stellte keine verlässliche DB-Sichtbarkeit zwischen dem Test-DbContext (`_db` aus `_scope`) und dem Request-DbContext der WebApplicationFactory sicher. EF Core in-memory ohne expliziten `InMemoryDatabaseRoot` garantiert keine gemeinsame Store-Sicht über verschiedene DbContext-Instanzen. `InMemoryDatabaseRoot` ist der offizielle EF-Core-Mechanismus für diesen Fall (dokumentiert in EF Core Docs "Sharing databases between tests"). `UseInternalServiceProvider` bleibt erhalten um den Npgsql-Konflikt zu vermeiden.

**Verworfen:** `Guid.NewGuid()` im Lambda (→ potentiell neue GUID pro Auflösung, obwohl `DbContextOptions` Singleton ist – fragil). Kein `UseInternalServiceProvider` – erzeugt "two providers registered" Konflikt mit Npgsql.

---

### ADR-S057-1: HTTP-Mocking in Frontend-Tests: MSW statt `vi.stubGlobal('fetch', ...)`

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:msw, frontend:typescript

**Entscheidung:** Alle Frontend-Tests, die HTTP-Calls involvieren, verwenden MSW (`msw/node`) als einzigen Mocking-Layer auf HTTP-Ebene.

**Begründung:** `vi.stubGlobal('fetch', ...)` mockt die Implementierung (die Funktion `fetch`), nicht den HTTP-Kontrakt. Ein Test der `expect(mockFetch).toHaveBeenCalledWith('/api/ingredients')` prüft, ist beim Wechsel von `fetch` auf `axios` sofort rot – nicht weil die URL falsch ist, sondern weil die Implementierung sich ändert. MSW intercepted auf Netzwerk-Ebene und ist damit unabhängig davon, welches HTTP-Primitiv (`fetch`, `axios`, `XMLHttpRequest`) die Service-Funktion intern nutzt.

**Konsequenz:** Tests gegen Service-Funktionen (`ingredientsApi.ts` etc.) und Komponenten-Tests die HTTP-Calls auslösen, setzen Handler via `server.use(http.get('/api/...', () => HttpResponse.json(...)))` und kennen keine Implementierungsdetails der Service-Schicht.

**Verworfen:** `vi.stubGlobal('fetch', ...)` – koppelt Test an Implementierung statt Kontrakt. `nock` – unterstützt kein modernes `fetch`. `fetchMock`/`jest-fetch-mock` – gleicher falscher Schnitt wie stubGlobal.

---

### ADR-S055-1: Stryker-JS: `main.tsx` aus `mutate` ausgeschlossen

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, frontend:typescript

**Entscheidung:** `!src/main.tsx` in `Client/stryker.config.json`.

**Begründung:** Bootstrap-Code (`createRoot`, `QueryClientProvider`, `StrictMode`) – kein testbarer Domänen- oder Anwendungslogik-Anteil. Kein sinnvoller Unit-Test möglich.

---

### ADR-S063-1: Stryker.NET + xUnit v3: MTP Runner erforderlich

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, tooling:build

**Entscheidung:** `"test-runner": "mtp"` in `stryker-config.json`. Test-Projekt: `OutputType=Exe`, `UseMicrosoftTestingPlatformRunner=true`, `TestingPlatformDotnetTestSupport=true` in `Server.Tests/mahl.Server.Tests.csproj`.

**Begründung:** Stryker.NET 4.x unterstützt xUnit v3 (`xunit.v3`) nicht über den klassischen VSTest-Runner – Mutanten werden als "Survived" reportiert, obwohl Tests sie korrekt killen würden (verifiziert: manuell falsche Route → Test schlägt fehl, aber Stryker sieht es nicht). xUnit v3 nutzt ein anderes Ausführungsmodell als xUnit v2. Der MTP (Microsoft Testing Platform) Runner, verfügbar ab Stryker 4.13, löst die Inkompatibilität. `TestingPlatformDotnetTestSupport=true` stellt sicher, dass `dotnet test` weiterhin funktioniert.

**Verworfen:** Weiterhin VSTest-Runner – 0% Mutation Score für alle Endpoints trotz korrekter Tests.

**Addendum (S132) – `dotnet test` im MTP-Modus:** Seit MTP 2 (ADR-S089-1, Addendum S132) ist der Weg über `TestingPlatformDotnetTestSupport=true` unter dem .NET-10-SDK nicht mehr unterstützt (Build-Fehler „Testing with VSTest target is no longer supported"). `dotnet test` läuft stattdessen im MTP-Modus, eingeschaltet über `global.json` (`"test": { "runner": "Microsoft.Testing.Platform" }`, Microsoft-Doku „Testing with dotnet test"). Die Property ist damit wirkungslos; Test-App-Argumente gehen ohne das VSTest-`--` direkt an `dotnet test`. Stryker (`"test-runner": "mtp"`) ist davon unberührt und unter MTP 2 geprüft (S132: Mutanten werden erkannt).

---

### ADR-S089-1: MTP-natives Coverage-Gate (coverlet.MTP bevorzugt)

**Status:** Accepted
**Tags:** scope:cross-cutting, tooling:build

**Kontext:** Das Test-Projekt nutzt den MTP-Runner (ADR-S063-1). Darunter ist `coverlet.collector` (VSTest-DataCollector) wirkungslos. Beim WSL-/ext4-Umzug (S089) zeigte sich, dass das Branch-Coverage-Gate dadurch nur über veraltete cobertura-Reports „bestand" (Stale-Masking).

**Entscheidung:** Das Coverage-Gate läuft über eine **MTP-native** Engine, bevorzugt **`coverlet.MTP`** (in der Dependency-Allowlist).

**Begründung:** `coverlet.MTP` reproduziert die bisherige Mess-Semantik (gleiche Engine; `--coverlet-skip-auto-props` schließt **präzise** nur Auto-Properties aus, nicht async/yield) → „100%" behält dieselbe Bedeutung; cobertura ist coverlet-nativ (Parser-kompatibel); OSS/inspizierbar.

**Verworfen:**
- **`coverlet.collector` (VSTest)** – unter dem MTP-Runner wirkungslos (Ursache des Stale-Maskings).
- **`Microsoft.Testing.Extensions.CodeCoverage`** – Auto-Props nur via breitem `CompilerGeneratedAttribute`-Exclude (schließt async/yield mit aus → überzeichnet ein 100%-Branch-Gate); Closed-Source. Bleibt **Fallback**.
- **Zurück zu VSTest** – Rückschritt gegen die xunit-v3/MTP-Wahl (ADR-S063-1).

**Addendum (S132) – umgesetzt, Status Accepted.** Die in S089 gescheiterten Versuche (`TypeLoadException` auf `TestHost.IDataConsumer`) lagen nicht an der Coverage-Engine, sondern an einem gemischten Graphen: Das Paket `xunit.v3` ist die **mtp-v1**-Variante (gebaut gegen MTP 1.x), `coverlet.MTP` verlangt MTP ≥ 2.0.2 (nuspec). Behoben durch Tausch auf **`xunit.v3.mtp-v2`** (dasselbe Framework, gleiche Version, gebaut gegen MTP 2) plus `coverlet.MTP` 10.0.1 und den MTP-Modus von `dotnet test` (ADR-S063-1, Addendum S132).
- **Messumfang wie vor S089:** nur `mahl.Server`, `--coverlet-skip-auto-props`. Die Datei-Ausschlüsse leitet `dotnet-test.py` aus den `!`-Einträgen von Strykers `mutate` ab – eine Liste statt zwei (die alte `coverlet.runsettings` hatte sie per Kommentar „gleiche Ausschlüsse wie stryker-config.json" kopiert).
- **Fail-closed:** coverlet.MTP hängt einen Zeitstempel an den Dateinamen (real: `coverage.cobertura.<ts>.xml`, abweichend vom Doku-Beispiel). Der Wrapper leert das Report-Verzeichnis vor dem Lauf und akzeptiert nur genau einen Report danach.
- **Nachgeholt:** Das Gate war seit S089 aus; beim Einschalten zeigte es 81,6 % Branch. Die Lücken waren überwiegend per Design unerreichbare Guards (ADR-S041-9, Addendum S132), zwei davon echte Testlücken.

---

## Code-Qualität & Abhängigkeiten

### ADR-S041-10: CA1515: `internal`-Pflicht via Analyzer erzwungen

**Status:** Accepted
**Tags:** scope:cross-cutting, tooling:analyzer

**Entscheidung:** CA1515 (`warning`) in `.editorconfig` für `{Server,Server/**}/*.cs`. Erzwingt die in `CODING_GUIDELINE_CSHARP.md` beschriebene `internal`-Pflicht statisch – Compiler blockiert `public`-Typen in `Server/`.

---

### ADR-S044-1: AwesomeAssertions statt FluentAssertions

**Status:** Accepted
**Tags:** scope:cross-cutting, tooling:dependencies, testing:integration-test

**Entscheidung:** `AwesomeAssertions` (Apache 2.0, permanent). Identisches API zu FluentAssertions v7 – Drop-in-Ersatz ohne Lizenzrisiko.

**Begründung:** FluentAssertions v8 wechselte zu kommerzieller Xceed-Lizenz. AwesomeAssertions entstand als Community-Fork auf Basis der letzten Apache-2.0-Commits.

**Verworfen:** FluentAssertions v7 – nur noch Security-Updates. FluentAssertions v8 – kostenpflichtige Lizenz.

---

### ADR-S044-2: xUnit v3 (`xunit.v3`) statt v2

**Status:** Accepted
**Tags:** scope:cross-cutting, tooling:dependencies, testing:integration-test

**Entscheidung:** `xunit.v3`. Modernere Architektur (Test-Projekte als standalone Executables), bessere Async-Unterstützung, aktive Entwicklung.

**Verworfen:** xUnit v2 – stabile API, aber keine neuen Features mehr.

---

### ADR-S044-3: DEPENDENCIES.md ohne Versionsnummern

**Status:** Accepted
**Tags:** scope:cross-cutting, tooling:dependencies

**Entscheidung:** Die Allowlist (`DEPENDENCIES.md`) enthält nur Package-Namen, keine Versionen. Versionen gehören ausschließlich in `Directory.Packages.props` (NuGet, siehe ADR-S137-1) bzw. `package.json`. Die Allowlist ist ein Zugangskontroll-Mechanismus, kein Versionsmanagement-Tool – Pinning erzeugt eine dritte Quelle die zwangsläufig divergiert und den Dependency-Hook bei legitimen Updates blockiert.

**Verworfen:** Versionen in Allowlist – Divergenzrisiko, unklare Semantik, Wartungsaufwand ohne Sicherheitsgewinn (CVEs besser via `dotnet list package --vulnerable` / `npm audit`).

---

### ADR-S137-1: Backend-Abhängigkeiten explizit, Paketversionen zentral

**Status:** Accepted
**Tags:** scope:cross-cutting, tooling:build, tooling:dependencies

**Entscheidung:** Ein Backend-Projekt kompiliert nur gegen das, was es selbst referenziert. Vier Bausteine, alle in den `Directory.*`-Dateien im Repo-Root:
- **Projekt-Referenzen:** `DisableTransitiveProjectReferences=true` – referenziert Server.Tests Server, sieht es Infrastructure nur, wenn es Infrastructure selbst referenziert.
- **Pakete anderer Projekte:** `PrivateAssets=compile;contentfiles;analyzers;build` für alle `PackageReference`. Laufzeit-DLLs fließen weiter, der Compiler sieht sie nicht. Der Wert ist vollständig ausgeschrieben, weil er den NuGet-Standard `contentfiles;analyzers;build` ersetzt statt ergänzt.
- **Paket-zu-Paket:** Target `CompileOnlyAgainstDirectPackages` entzieht dem Compiler jedes Paket, das nicht direkt referenziert ist (Kennung `NuGetSourceType=Package` am `ReferencePath`, Framework-Referenzen bleiben). Ausnahmen trägt die `.csproj` als `IndirectCompileReference` mit Pflichtfeld `Reason` – für Fälle, in denen der Compiler B verlangt, obwohl der eigene Code nur A benutzt: A erbt öffentlich von Typen aus B (CS0012), oder A ist ein Sammelpaket (`xunit.v3.mtp-v2`, dessen beim Build generierter Code gegen die Bausteine kompiliert).
- **Versionen:** Central Package Management (`Directory.Packages.props`). EF Core, Relational und Design teilen sich die Property `EntityFrameworkCoreVersion`. Die Analyzer (SonarAnalyzer, Meziantou) sind `GlobalPackageReference`.

Zwei Befunde, die die Gestalt erklären:
- **Analyzer fließen über Projekt-Referenzen trotz `PrivateAssets=analyzers` weiter** (SDK 10.0.301): `project.assets.json` führt keine Analyzer-Assets, das SDK liest sie aus dem Paketordner. Der OpenAPI-Source-Generator aus `Microsoft.AspNetCore.OpenApi` lief so in Server.Tests und erzeugte Code gegen `Microsoft.OpenApi`, das dort nicht mehr sichtbar ist. Target `RemoveOpenApiGeneratorOutsideWebProjects` entfernt ihn aus allen Nicht-Web-Projekten.
- **Die Grenze „direkt genutzt" vs. „nur über die API von A" kennt der Compiler nicht.** Erbt ein Typ aus A öffentlich von B, verlangt er B (CS0012). Deshalb Ausnahmeliste statt einer reinen Regel.

**Begründung:** Implizite Abhängigkeiten brechen fern vom Ort der Änderung: Entfernt ein Projekt oder Paket eine Abhängigkeit, scheitert ein anderes, das sie unbemerkt mitbenutzt hat. Sie verbargen zudem eine Versionsschere (EF Core 10.0.4 über Npgsql gegen 10.0.5 über Design: grüner Build, Laufzeitfehler `Could not load file or assembly 'Microsoft.EntityFrameworkCore, Version=10.0.5.0'`). Mit expliziten Referenzen steht dieselbe Version in mehreren Projekten – ohne zentrale Versionen wäre das die nächste Divergenzquelle.

**Verworfen:**
- Nur die beiden Schalter ohne Paket-zu-Paket-Prüfung – ließe die häufigste Form (Paket A bringt B, Code nutzt B) unentdeckt.
- `Microsoft.OpenApi` zusätzlich in Server.Tests referenzieren, statt den Generator zu entfernen – Schein-Abhängigkeit, nur damit ungenutzter generierter Code kompiliert.
- Alle über A hereinkommenden Pakete direkt referenzieren statt Ausnahmen (auch Docker.DotNet, xUnit-Bausteine) – macht API-Details fremder Pakete zu eigenen Abhängigkeiten.

---

## HTTP-Caching & Optimistic Concurrency

### ADR-S058-1: Globale ETag-Policy: alle mutierbaren Ressourcen

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching

**Entscheidung:** Alle Endpoints erhalten ETags – keine Ausnahmen.

**Begründung:** Jeder GET-Endpoint profitiert von HTTP-Caching (304). PUT/PATCH/DELETE brauchen zusätzlich If-Match für Optimistic Concurrency. Die Unterscheidung "mutierbar vs. nicht mutierbar" ist irrelevant – ETags sind auf GET unabhängig davon sinnvoll. Cross-Cutting-Concern: sobald die Grundstruktur steht, kostet jede weitere Entity minimal.

---

### ADR-S058-2: Zwei Verwendungszwecke: HTTP-Caching und Optimistic Concurrency

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching, http:412

**Entscheidung:** Derselbe ETag-Wert wird für beide Zwecke eingesetzt:

| Zweck | Request-Header | Response-Status |
|-------|---------------|-----------------|
| HTTP-Caching | `If-None-Match: "..."` bei GET | 304 Not Modified |
| Optimistic Concurrency | `If-Match: "..."` bei PUT/PATCH/DELETE | 412 Precondition Failed |

---

### ADR-S058-3: ETag-Quelle: xmin (Single Resource) / Content-Hash (Collection)

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching, db:xmin

**Entscheidung:**

**Single-Resource-Endpoints** (`GET /api/ingredients/{id}` etc.):
ETag = PostgreSQL `xmin`-Wert des Rows, hex-kodiert (z.B. `"a3f2c1b4"`).
EF Core Npgsql: `UseXminAsConcurrencyToken()`. Keine extra Spalte – PostgreSQL pflegt xmin automatisch.

**Collection-Endpoints** (`GET /api/ingredients` etc.):
ETag = SHA-256-Hash der serialisierten JSON-Response-Body (hex-kodiert).

**Begründung Single-Resource xmin:**
xmin koppelt HTTP-ETag und EF Core Concurrency-Token in einem Mechanismus. EF Core wirft `DbUpdateConcurrencyException` automatisch wenn xmin beim UPDATE nicht mehr übereinstimmt → 412. 304-Check ist ein billiger `SELECT xmin`-Query ohne Full-Row-Fetch.

Content-Hash für Single Resources würde zwei getrennte Checks erfordern (Hash-Vergleich + EF Core xmin intern) – redundant und inkonsistent.

**Begründung Collection Content-Hash:**
Kein einzelner DB-Wert bildet den Collection-Zustand korrekt ab. `MAX(xmin)` ist DELETE-blind. `SUM(xmin)` wäre für modernes PostgreSQL (9.4+: VACUUM FREEZE ändert xmin nicht mehr) korrekt und günstig, ist aber kein etabliertes Muster und PostgreSQL-spezifisch. Content-Hash ist portabel, verständlich und für diese App schnell genug.

**Verworfen:** `MAX(xmin)` für Collections – blind gegenüber Deletes.
**Verworfen:** `SUM(xmin)` für Collections – korrekt für PostgreSQL 9.4+, aber kein etabliertes Muster; eingeschränkte Portabilität.
**Verworfen:** Content-Hash für Single Resources – bricht die EF Core Concurrency-Token-Kopplung.

---

### ADR-S106-1: Erste Single-Resource-xmin-ETag-Umsetzung: POST als ETag-Quelle, manuelle xmin-Konfiguration

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching, db:xmin

**Entscheidung:** `DELETE /api/ingredients/{id}` (US-904 run-10) ist der erste mutierende Single-Resource-Endpoint im Projekt und damit die erste konkrete Umsetzung von ADR-S058-1/ADR-S058-3 (xmin-ETag + If-Match). Zwei Abweichungen von der ursprünglichen Formulierung dieser ADRs:

1. **Kein `GET /api/ingredients/{id}`.** `POST /api/ingredients` liefert den xmin-ETag der neu angelegten Zeile im `ETag`-Response-Header – das ist der ETag, den ein Client für ein nachfolgendes `If-Match` bei DELETE/PUT/PATCH braucht. Ein dedizierter Single-Resource-GET-Endpoint ist bewusst nicht Teil dieser Umsetzung.
2. **`UseXminAsConcurrencyToken()` existiert nicht** in `Npgsql.EntityFrameworkCore.PostgreSQL` 10.0.1 (per Assembly-Introspektion verifiziert – frühere Annahme aus allgemeinem Wissen, keine belastbare Quelle). Stattdessen manuelle Shadow-Property-Konfiguration in `MahlDbContext.OnModelCreating`:
   ```csharp
   modelBuilder.Entity<IngredientDbType>()
       .Property<uint>("xmin")
       .HasColumnType("xid")
       .ValueGeneratedOnAddOrUpdate()
       .IsConcurrencyToken();
   ```
   Funktional identisch zum (nicht vorhandenen) Helper: `xmin` bleibt eine reine Postgres-Systemspalte (keine Migrations-DDL), EF Core wirft `DbUpdateConcurrencyException` bei stale `OriginalValue` automatisch.

**Begründung:** Beide Punkte sind reine Implementierungsdetails, keine Abweichung von der Kernentscheidung (xmin als Single-Resource-ETag-Quelle, ADR-S058-3 bleibt unverändert gültig). Dokumentiert, damit zukünftige Single-Resource-Endpoints (z.B. Recipes) dasselbe Muster übernehmen, statt den fehlenden Helper erneut zu suchen.

---

### ADR-S106-2: If-Match-Fehlerbehandlung: 428/400/412-Dreiteilung, kein `*`/Weak/List-Support

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, http:delete, http:400

**Entscheidung:** Ein If-Match-Header auf `DELETE /api/ingredients/{id}` fällt in genau eine von drei Kategorien:

| Zustand | Status |
|---------|--------|
| Header fehlt komplett | 428 Precondition Required |
| Header vorhanden, aber nicht zu einem xmin parsebar (non-hex, Overflow, leer, `*`, weak `W/"..."`, Multi-Value-Liste) | **400 Bad Request** |
| Header vorhanden, wohlgeformt, aber stale (parst, matcht aber nicht den aktuellen xmin) | 412 Precondition Failed |

400-Body (analog `NotFoundProblem`, ADR-S054-6): `detail: "Der If-Match-Header ist ungültig."`, `errorCode: "INVALID_IF_MATCH"`.

`*` (RFC-7232-Wildcard), weake ETags und Multi-Value-Listen werden bewusst **nicht** unterstützt (YAGNI) – konsistent zum bereits bestehenden Nichtsupport in `ETagMiddleware` (nur Single-Tag-Ordinal-Vergleich). Ein solcher Wert fällt in die 400-Kategorie statt eine eigene Semantik zu bekommen.

Technisch: `XminETag.TryParse(string, out uint)` statt einer werfenden `Parse`-Variante (die bei malformed Input eine unbehandelte `FormatException`/`OverflowException` → 500 durchschlagen ließe, Stack-Trace-Leak-Risiko). `TryParse` folgt dem Standard-.NET-Idiom (wie `uint.TryParse` selbst) statt Result/ROP: ein nicht-parsebarer If-Match ist ein technischer HTTP-Protokoll-Parsing-Fehler, kein Domänen-/Validierungsfehler (docs/guidelines/csharp-rop.md: ROP gilt für Domänenfehler).

**Verworfen:** `*`/Weak/List-Support jetzt einführen – kein Konsument, YAGNI (konsistent zur bestehenden ETagMiddleware-Entscheidung).
**Verworfen:** `Parse` als werfende Methode behalten und im Endpoint mit `try/catch` abfangen – `TryParse` ist das idiomatische .NET-Muster für einen erwarteten Fehlerfall ohne Exception-Overhead.

---

### ADR-S106-3: Querschnitts-Protokoll-/Invarianten-Tests ohne treibendes Gherkin-Szenario tragen keinen US-Tag

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:integration-test, testing:gherkin

**Entscheidung:** Backend-Integrationstests und Frontend-Komponententests, die NICHT von einem Gherkin-Szenario getrieben sind, tragen bewusst KEINEN `USxxx_`-Tag. Zwei Kategorien:
1. **Protokoll-/Infrastruktur-Mechanik** – HTTP-Precondition-Verhalten aus einer Querschnitts-ADR (ETag-Format, `If-Match`-Pflicht 428/400/412, POST-liefert-ETag; ADR-S058-1/-3, ADR-S106-1/-2). Präzedenz: die `ETagMiddleware`-Tests (Collection-ETag) tragen ebenfalls keinen US-Tag.
2. **Stryker-blinde Invarianten** – Tests, die eine bewusste Reihenfolge-/Prioritäts-Invariante gegen Refactoring-Regression pinnen, die Stryker strukturell nicht fangen kann (Statement-Reorder ist kein Mutant; z.B. die 404-vor-If-Match-Dominanz, ADR-S000-5-Addendum). Dieselbe Klasse wie ein Fokus-Prioritäts-Pin, den ein 100 %-Mutation-Score über Einzelfälle allein nicht absichert.

**Begründung:** `docs/process/e2e-testing.md` verlangt US-Tag + ScenarioType als Spec↔Test-Traceability für **szenario-getriebene** Tests. Ein Querschnitts-/Invarianten-Test hat per Definition kein einzelnes treibendes Szenario; ein erzwungener US-Tag wäre eine falsche Traceability-Behauptung. Zentral hier dokumentiert, statt in jedem betroffenen Test einzeln (vermeidet die Kommentar-Wiederholung über die betroffenen Tests und deren Drift).

**Guard (Abgrenzung zu Gold-Plating):** Ein US-Tag-loser Test MUSS per Kommentar einer der beiden Kategorien zugeordnet sein – **Protokoll-/Infrastruktur-Mechanik** oder **Stryker-blinde Invariante** – samt Angabe, welche ADR bzw. welche Invariante. Prüft ein Test hingegen Domänen-/Szenario-Verhalten, ist US-Tag + Gherkin-Szenario Pflicht – fehlt beides, ist es eine Outside-In-Verletzung / Gold-Plating (review-checklist.md „Test-Audit").

**Verworfen:** Die Ausnahme pro betroffenem Test als Kommentar wiederholen – driftet und macht die Grenze „legitime Infra-Ausnahme vs. Gold-Plating" für jeden Review neu verhandelbar.

**Addendum (S169) – dritte Kategorie „Vertrag aus dem Feature-Kopf" abgelöst:** Bis S169 gab es eine dritte Kategorie: eine Regel im Kopf einer Feature-Datei, die statt als Szenario per Komponenten- oder Integrationstest gesichert war, mit einem Vermerk der Absicherung und des Laufs an der Regel (etwa „während des Ladens kein Leerzustand"). Solche Regeln sind seitdem Szenarien. Ihre bisherigen Tests verweisen per `// Szenario:` auf das Szenario und tragen dessen US-Tag bzw. `CROSS_`-Präfix im Namen; Akzeptanztest ist der E2E-Test, oder nach festgestellter E2E-Unmöglichkeit ein Test mit `// Ebene:` (ADR-S041-7, Addendum S169).

---

### ADR-S000-12: Implementierungsreihenfolge ETag-Support

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching

**Entscheidung:** ETag-Support wird pro Endpoint beim Szenario-Schritt eingebaut, der den Endpoint erstmalig mit echten DB-Daten belegt. Nicht in Skeleton-Stubs (hardcoded Antworten haben keinen sinnvollen ETag).

`GET /api/ingredients` erhält ETag-Support in US-904 Szenario 2 (erster GET mit echten DB-Rows).

**Addendum (S084) – Präzisierung für Content-Hash-Collections:** Diese „pro Endpoint / nicht in Stubs"-Regel gilt **nur noch für xmin-Single-Resource-ETags** – die brauchen einen echten DB-Row, ein Stub ohne Row hat keinen sinnvollen xmin. Für **Content-Hash-Collection-ETags gilt sie nicht**: Sie werden von einer generischen Middleware (ADR-S084-1) für jede GET-200-Response gebildet, sobald die Middleware registriert ist – es gibt kein per-Endpoint-Opt-in. Die ursprüngliche Begründung „hardcoded Antworten haben keinen sinnvollen ETag" trifft auf Content-Hashes nicht zu: der SHA-256-Hash eines hartkodierten `[]`-Body ist stabil und valide. Der ETag für `GET /api/ingredients` wurde daher nicht „im GET-Szenario", sondern nachgelagert im ETag-Querschnitts-Zyklus (S084) als Middleware umgesetzt.

---

### ADR-S084-1: Collection-ETag via generische Response-Middleware

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching

**Entscheidung:** Der Collection-Content-Hash-ETag (ADR-S058-3) wird von einer **einzigen generischen Response-Middleware** gebildet, nicht pro Endpoint. Die Middleware puffert jede **GET**-Response, bildet bei **Status 200** den SHA-256-Content-Hash des serialisierten Body, setzt ihn als `ETag`-Header und behandelt `If-None-Match` → 304 uniform. Nicht-GET- und Nicht-200-Responses werden unverändert durchgereicht. Registrierung einmalig in `Program.cs` vor dem Endpoint-Mapping (`app.UseCollectionETag()`).

**Begründung:** Content-Hash ist endpoint-agnostisch (er hasht nur den Body) – eine generische Middleware erfüllt die „alle Endpoints"-Policy (ADR-S058-1) mit einer Implementierung (DRY). Die 304-Logik ist ein echter Querschnitts-Concern.

**Voraussetzung – deterministische Serialisierungs-Reihenfolge:** Der Content-Hash ist nur dann ein stabiles Caching-Token, wenn der Endpoint die Collection in **deterministischer Reihenfolge** serialisiert. Ohne `ORDER BY` ist die PostgreSQL-Reihenfolge undefiniert → der Hash variiert bei identischen Daten → `If-None-Match` matcht nie → 304 feuert nie (Daten bleiben korrekt, das Caching ist aber wirkungslos – ein Effektivitäts-, kein Korrektheits-Bug). Jeder Collection-Endpoint mit Content-Hash-ETag muss daher deterministisch sortieren.

---

### ADR-S084-2: ETag-Format & -Vergleich: voller Hash, ordinal, keine Casing-Normalisierung

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching, testing:mutation

**Entscheidung:**
- **Format:** Collection-ETag = `$"\"{Convert.ToHexString(SHA256.HashData(body))}\""` – **voller** SHA-256-Hash als Uppercase-Hex in doppelten Quotes. **Keine Truncation.**
- **Casing:** Uppercase entsteht direkt aus `Convert.ToHexString` – **kein** nachgelagerter `.ToUpperInvariant()`/`.ToLowerInvariant()`-Call.
- **Vergleich:** `If-None-Match` wird **ordinal/verbatim** mit dem ETag verglichen (`StringValues ==` ist ordinal) – **nie** case-insensitive. Der Frontend-Client echo't den ETag verbatim zurück (RFC 7232: opake, octet-genaue Tokens; verbatim auch im Frontend-Cache, ADR-S084-3).

**Begründung (Anti-Stryker-Survivor):** Jede Casing-Normalisierung (`.ToUpper()/.ToLower()` auf Vergleichsseite) ist **un-killbar**: Da der Client verbatim echo't, stimmt die Schreibweise immer schon überein – der Mutant „Normalisierung entfernt" ändert das Ergebnis nie. Ebenso erzeugt `Substring(0, 16)` (Truncation) eine Magic-Number-Mutante, die ohne zusätzliche Längen-Assertion überlebt. Voller Hash + ordinaler Vergleich + Casing direkt aus dem Encoder = **0 Suppressionen**. Diese Regel gilt für alle künftigen ETag-Endpoints.

**Verhältnis zu bestehenden Docs:** Präzisiert ADR-S058-3 (dort nur „SHA-256-Hash … hex-kodiert"). Die Notiz in `coding-guideline-csharp.md` §6 „erste 16 Zeichen hex genügen" wird auf den vollen Hash korrigiert. **Kosmetische Divergenz:** xmin-Single-Resource nutzt lowercase (`{xmin:x8}`), Collection-Content-Hash uppercase – akzeptiert, da unabhängige opake Tokens, die nie miteinander verglichen werden.

---

### ADR-S084-3: Frontend-Conditional-Layer (HTTP-Conditional-Requests)

**Status:** Accepted
**Tags:** scope:cross-cutting, http:etag, arch:caching, frontend:react

**Entscheidung:** Ein generischer Service-Helper `conditionalGetJson<T>(url)` (`Client/src/services/conditionalGet.ts`) hält einen modul-lokalen Cache `URL → { etag, body }`, sendet bei vorhandenem ETag `If-None-Match` und liefert bei `304` den gecachten Body. Bei `200` werden ETag + Body (verbatim, keine Normalisierung) gecacht. `fetchIngredients` nutzt diesen Helper.

**Begründung:** react-query macht von Haus aus **keine** HTTP-Conditional-Requests. Ohne diese Schicht hätte der Backend-ETag keinen Konsumenten – der 304-Spareffekt entsteht nur, wenn der Client `If-None-Match` sendet. Eine Frontend-seitige Cache-Invalidierung ist nicht nötig: Nach einem POST ändert sich der Backend-Content-Hash → `If-None-Match` matcht nicht mehr → 200 mit neuem Body → der Cache aktualisiert sich selbst.

**Testung:** Auf der Service-Client-/HTTP-Boundary via MSW (ADR-S041-5-Addendum), nicht E2E – die Conditional-Mechanik ist auf E2E-Ebene nicht beobachtbar (gerenderter Output identisch bei 200 und 304).

**Addendum (S111) – zweite Ursache für „auf der Komponente nicht beobachtbar": React Query verschluckt Fehler aus `onSuccess`.** Bisher lag der Grund für einen Service-Client-Test stets darin, dass die Mechanik im DOM keine Spur hinterlässt (If-None-Match, If-Match). In run-11 kam ein anderer Fall dazu: Ein Mutant in `restoreIngredient`s Status-Verzweigung lässt den Konflikt-Zweig auf eine `200`-Antwort laufen, deren Body das erwartete Feld nicht hat → `TypeError` beim Aufbau der Snackbar. Dieser Fehler wird von React Query **innerhalb** des `onSuccess`-Callbacks abgefangen, erreicht also weder eine Error-Boundary noch den Testlauf; `closeDialog` und der Listen-Refetch sind zu dem Zeitpunkt bereits gelaufen und stammen ohnehin aus dem GET, nicht aus dem geparsten Wert. Der Komponenten-Test bleibt deshalb grün, obwohl der Code defekt ist. Konsequenz: Nicht nur DOM-lose Mechanik, sondern auch **Logik, deren Fehlschlag in einem Framework-Callback verschluckt wird**, gehört auf die Service-Client-Schicht. Quelle: frontend-layer-implementer, run-11.

---

### ADR-S084-4: Playwright besitzt den Backend-Lebenszyklus für E2E (Poka-Yoke gegen stale Backend)

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:e2e, tooling:build

**Kontext/Problem:** Playwright startete nur Vite (`reuseExistingServer:true`); das Backend war ein separat/manuell verwalteter Prozess (`ASPNETCORE_URLS=…5059 dotnet run`). Ein **veralteter** Backend-Prozess (z.B. von vor einem Code-Change) wurde von der E2E-Suite **still mitgetestet** → irreführende Ergebnisse. In S084 kostete genau das ~1 h Fehlersuche: ein pre-S083-Prozess lieferte hartkodiert leere GETs, wodurch der „Zutat anlegen"-E2E scheinbar fehlschlug, obwohl der aktuelle Code korrekt war.

**Entscheidung:** Playwright besitzt den Backend-Lebenszyklus für E2E. `playwright.config.ts` → `webServer`-Array mit Backend-Eintrag (`dotnet run --project ../Server`, `env: { ASPNETCORE_URLS: 'http://localhost:5059' }`, `reuseExistingServer: false`, `url: /api/ingredients`). Jeder E2E-Lauf **baut & startet das Backend frisch aus dem Quellcode** und fährt es danach herunter. Ebenso Vite (Addendum S169 unten).

**Begründung:** `reuseExistingServer:false` macht es **strukturell unmöglich**, dass ein veralteter Prozess mitgetestet wird (einzige Variante mit echter Garantie). Die `url`-Readiness-Probe (`/api/ingredients`) verifiziert die DB-Verbindung und wärmt EF/JIT → mindert zugleich das Cold-Start-Race. Fehlerfälle werden **laut**: Port belegt → Konflikt; Build-Fehler → webServer-Start scheitert; DB down → Readiness-Timeout.

**Verworfen:**
- **Status quo** (manuelles Backend, kein Check) – kein Poka-Yoke, verlässt sich auf Disziplin.
- **Leichter Pre-Flight-Guard** (Probe auf ETag-Header) – fängt nur „down"/„pre-ETag-stale", keine echte Build-Identität.
- **Build-Identitäts-Guard** (Git-SHA-Endpoint vs. HEAD) – leck bei dirty working tree (uncommittete Änderungen ≠ HEAD-SHA), zusätzliche Infra nötig.

**Kosten:** wenige Sekunden Mehraufwand pro E2E-Lauf (Build/Start/Warmup); kein paralleles eigenes Backend auf 5059 während E2E; Postgres muss laufen.

**Addendum (S098) – E2E-DB-Isolation (per-Test) & eigene E2E-Datenbank (löst die vormalige Tech-Debt „E2E-Postgres ohne Per-Run-Reset"):** Der hier etablierte E2E-`webServer` bekommt zusätzlich `ASPNETCORE_ENVIRONMENT: 'E2E'`. Damit:
- **Eigene DB:** `appsettings.E2E.json` → `Database=mahl_e2e` – die E2E fasst die dev/prod-DB `mahl` nie an.
- **Schema pro Lauf:** In der E2E-Umgebung führt `Program.cs` beim Start `MigrateAsync()` aus (provisioniert `mahl_e2e` bei Bedarf) und mappt einen **nur dann existierenden** Test-Support-Endpoint `POST /api/test/reset` (`E2ETestSupport.cs`). Außerhalb E2E existieren beide nicht → kein dev/prod-Runtime-Risiko.
- **Per-Test-Isolation:** Ein Playwright-`beforeEach` ruft den Reset vor **jedem** Test. Der Reset **TRUNCATEt alle Tabellen generisch aus dem EF-Modell** (`db.Model` – kein Pflegeaufwand bei neuen Entitäten). TRUNCATE statt DROP+Recreate, weil die laufende App eine offene Verbindung zu `mahl_e2e` hält (DROP scheitert an aktiven Connections) und TRUNCATE keinen Schema-Rebuild pro Test braucht. `RESTART IDENTITY` ist bei UUIDv7-PKs (ADR-S030-1) folgenlos, aber future-proof; `CASCADE` löst die FK-Reihenfolge.

**Warum echtes Postgres statt EF-InMemory:** E2E lebt von Produktions-Fidelity (dieselbe Abwägung führte später auch die Backend-Integrationstests auf Postgres, ADR-S105-1): EF-InMemory ist keine relationale DB und würde Unique-Constraints (US-904 „Name-Eindeutigkeit"), `xmin`-basierte ETags (ADR-S058-3), `maxlength` und die Migrations-Korrektheit **nicht** abdecken. Der Reset läuft bewusst über einen HTTP-Port (ADR-S041-1: Tests sprechen die App über ihre Ports an), nicht über einen direkten DB-Client.

**Mutation-Testing:** `E2ETestSupport.cs` ist aus der Backend-Stryker-`mutate`-Liste ausgeschlossen (analog `Program.cs`-Bootstrap) – E2E-only-Scaffolding, das von den Backend-Unit-Tests nicht ausgeführt wird und keine Domänen-/Applikationslogik trägt; seine Korrektheit wird von der E2E-Suite selbst belegt (die loud `expect(status).toBe(204)`-Reset-Assertion im `beforeEach`).

**Grenze / offen:** Reset ist per-Test bei Single-Worker (aktuelle Config). Seed-Daten (später): idempotenter Insert nach dem Truncate im Reset-Endpoint.

**Addendum (S169) – Vite frisch und mit `--force`:** Der Vite-Eintrag startet `npm run dev -- --force` mit `reuseExistingServer: false`. **Kontext:** Die frühere Begründung für den Reuse („nie stale dank Hot-Reload") trägt nicht. Mit gültigem Dep-Cache (`Client/node_modules/.vite/deps`) entdeckt Vite einen neu importierten Bibliotheks-Pfad (etwa `@mui/material/Divider`) erst beim Laden der Seite, bündelt nach und lädt die Seite komplett neu („optimized dependencies changed. reloading"), mitten im Test. Belege: der Optimizer-Quelltext von Vite 8.4.1, eine Reproduktion mit dem Vite-Log und ein Gegenprobe-Test, der dadurch an der falschen Stelle rot wurde. Mit `--force` verwirft Vite den Cache beim Start und bündelt alle statischen Importe vorab: kein Neuladen, in der Gegenprobe mit einem anderen neuen Import belegt. Das wirkt nur bei einem frisch gestarteten Vite, daher kein Reuse. **Kosten:** Ein eigener Vite auf 5173 bricht den E2E-Start laut ab (Port-Konflikt), wie beim Backend. Zudem bündelt jeder Lauf die Bibliotheken neu. **Verworfen:** nur `--force` mit Reuse (ein laufender Vite behielte das Neuladen); `optimizeDeps.include` mit Globs (wirkt auch im Dev-Betrieb und bündelt ganze Pakete vorab, etwa das Icon-Paket); E2E gegen den Produktions-Build (großer Umbau, ein Client-Build vor jedem Lauf).

---

### ADR-S112-2: E2E erbt die Produktions-Konfiguration; Umgebungsnamen sind allow-gelistet

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:e2e, tooling:build

**Kontext/Problem:** E2E läuft als eigene Umgebung (`ASPNETCORE_ENVIRONMENT=E2E`, ADR-S084-4 Addendum). Jede Konfigurationsabweichung zwischen E2E und Produktion ist damit ein blinder Fleck: Ein grüner E2E-Lauf sagt über Produktion nur so viel aus, wie beide Konfigurationen übereinstimmen. Der Ist-Zustand ist gut – `appsettings.E2E.json` überschreibt ausschließlich den Connection-String, eine `appsettings.Production.json` existiert gar nicht – beruhte aber allein auf Disziplin und war nirgends festgehalten.

**Entscheidung:**
1. **Layering:** Alles Gemeinsame steht in `appsettings.json`. Umgebungsspezifische Dateien enthalten **nur Abweichungen**, und zwar nur pfad-artige (Connection-String, Log-Ziele). Jede weitere Abweichung braucht eine Begründung mit ADR-Bezug.
2. **Prüfung:** Ein Test hält die Schlüssel der umgebungsspezifischen Dateien gegen eine Allow-Liste; ein nicht gelisteter Override schlägt fehl.
3. **Umgebungs-Allow-Liste:** Beim Start prüft die App ihren `EnvironmentName` gegen eine feste Liste und bricht andernfalls mit einer Meldung ab, die die erlaubten Werte nennt. **Dieselbe Liste** treibt die Umgebungs-Aufzählung im Fehlerpfad-Test aus ADR-S112-1.

**Begründung:** Punkt 1 ist gängige Konfigurations-Praxis und macht Divergenz sichtbar statt möglich. Punkt 3 verhindert, dass eine nie getestete Umgebung überhaupt startet, und koppelt Betrieb und Test an eine einzige Quelle – ohne diese Kopplung driften Test-Aufzählung und Realität auseinander. Ein Umgebungs-Tippfehler wird dadurch zum lauten Startabbruch statt zu stiller Divergenz.

**Kosten:** Eine neue Umgebung erfordert eine Code-Änderung (Eintrag in der Liste). Das ist gewollt: Sie landet damit zwangsläufig auch im Test.

**Grenze / offen:** Das schließt **nicht** aus, dass die Konfigurationsdatei einer erlaubten Umgebung im Betrieb verändert wird – dagegen hülfe nur Konfiguration im Code, was für diese Anwendung unverhältnismäßig ist (bewusst gezogene Grenze: keine Höchstsicherheits-Ansprüche, nur keine unnötigen Lücken). Der Startup-Guard muss auch greifen, wenn der Host von Werkzeugen gebaut wird (`dotnet ef`, `WebApplicationFactory`); beide laufen als `Development` und stehen damit auf der Liste – beim Umsetzen **verifizieren**, nicht annehmen. Umsetzung ab MVP gemeinsam mit ADR-S112-1.

---

### ADR-S112-3: E2E fälscht keine Backend-Antworten – Fehlerzustände werden real ausgelöst

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:e2e, arch:error-handling

**Kontext/Problem:** Die `@NFR-resilience`-Szenarien fordern Fehlerzustände (Backend nicht erreichbar, Serverfehler), die im Normalbetrieb nicht auftreten. Die E2E-Suite nutzt `page.route` bisher **ausschließlich** mit `route.continue()` – sie verzögert echte Anfragen, fabriziert aber nie Antworten. Eine Politik dazu fehlte; damit stand bei jedem neuen Fehler-Szenario neu zur Debatte, ob `route.fulfill()` erlaubt ist.

**Entscheidung:**
1. **In E2E wird nichts gemockt, soweit möglich.** Ein Fehlerzustand wird **real ausgelöst**, nicht als Antwort fabriziert.
2. **Test-Support-Endpoints** (E2E-only, gegatet wie `/api/test/reset`) sind zulässig, wenn die realen Alternativen unverhältnismäßig wären.
3. **Muster für Serverfehler:** ein Fault-Endpoint, der **out-of-band** scharfgestellt wird (`POST /api/test/fault` mit einem Matcher für den nächsten Request); der nächste passende Request wirft dann in der **echten** Pipeline. Das Frontend ruft nichts Künstliches auf – es wird ganz normal bedient und trifft den echten Endpoint.
4. **Nicht herstellbare Vorbedingungen:** Ist eine Zusicherung in Produktion realistisch, im E2E-Harness aber nicht echt herstellbar, wird sie **nicht** per gefälschter Antwort in E2E erzwungen, sondern als Querschnitts-/Infra-Test unterhalb E2E nachgewiesen (Ausnahme aus ADR-S106-3, Ausweispflicht per Kommentar gilt).

**Begründung:** Eine gefälschte Antwort testet den Client gegen eine Erfindung des Tests, nicht gegen das System – und maskiert genau die Abweichungen zwischen simuliertem und echtem Verhalten, die E2E aufdecken soll. Punkt 3 hält die Fälschungsfreiheit auch für Fehlerpfade aufrecht: Echt sind Request, Pipeline, Exception, Antwort, Netzwerkweg und Frontend-Pfad; gestellt ist allein der Zeitpunkt des Auslösers. Punkt 4 verhindert, dass „lässt sich in E2E nicht herstellen" zur Generalvollmacht fürs Mocken wird – die Alternative ist eine Ebene tiefer, nicht eine Fälschung höher.

**Anwendungsfall (S112):** „Die UI zeigt keine technischen Fehlerdetails an, falls der Server doch welche sendet." In Produktion realistisch (Fehlkonfiguration), in E2E nicht herstellbar – der Server sendet dort nach ADR-S112-1 per Konstruktion keine Details. Fällt damit unter Punkt 4: Infra-Test auf Komponentenebene, **kein** Gherkin-Szenario. Ein zwischenzeitlich in `features/resilience.feature` eingefügter Schritt dafür wurde wieder entfernt.

**Verworfen:**
- **`route.fulfill()` als Normalfall** – billigste, aber unehrlichste Variante; testet gegen eine Erfindung.
- **Zweiter Stub-Server, der 500 liefert** – wirkt „echter", weil eigener Prozess, umgeht aber denselben Server, dessen Konfiguration geprüft werden soll. Kein Fake (kein Verhalten), nur ein Out-of-Process-Stub.
- **DB-Container stoppen** – erzeugte zwar einen echten Fehler, reißt aber die geteilte Dev-DB mit ab (`docker-compose.yml`: ein Postgres für `mahl` und `mahl_e2e`) und macht Folgetests kaputt.

**Grenze / offen:** Für „Backend nicht erreichbar" (F-NET) bleibt die Umsetzung offen; sie wird mit der Offline-Funktionalität entschieden (dann bevorzugt über einen Proxy, der die Verbindung real unterbricht). „Sitzung abgelaufen" (`@NFR-resilience-auth`) wird mit der Auth-Arbeit entschieden und braucht dann entweder eine begründete Konfigurations-Abweichung nach ADR-S112-2 (kurze Token-Lebensdauer) oder ein Test-Support-Mittel nach Punkt 2.

---

### ADR-S112-5: Querschnitts-Verhalten wird durch geteilte Implementierung garantiert, nicht durch wiederholte Szenarien

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:e2e, frontend:react, arch:testing

**Kontext/Problem:** Verhalten wie Pending-Sperren, Undo-Toast oder Fokusführung ist nicht feature-spezifisch – es soll in **jeder** Liste und auf **jeder** Seite gleich sein. Die Konvention der Querschnitts-Feature-Dateien (`resilience.feature`, `interaction.feature`) lautet „eine Seite als Vertreter". Ein Vertreter belegt das Verhalten aber nur für seine eine Instanz; was die übrigen Seiten tun, ist damit nicht gesichert. Solange genau **eine** Liste existiert, fallen Vertreter und Gesamtheit zusammen – die Lücke entsteht erst mit der zweiten Seite (US-602).

**Entscheidung – vier Schichten, jede mit eigener Aufgabe:**

| Ebene | Mittel | Leistet |
|-------|--------|---------|
| Implementierung | geteilte Komponente/Hook (`useDeleteWithUndo<T>`, `<PendingButton>`) | verhindert Drift **durch Konstruktion** |
| Umgehungsschutz | Import-Guard (ESLint `no-restricted-imports`) | verhindert, dass Verhalten danebengebaut wird |
| Nachweis | eine Testsuite, parametrisiert über ein Page-Object-Interface je Seite | belegt Gleichverhalten dort, wo Konstruktion es nicht erzwingt |
| Geltungsbereich | Fähigkeits-Deklaration je Seite | nicht jede Seite zeigt jedes Querschnittsverhalten – jede deklariert, welche Verträge für sie gelten |

**Migrationsreihenfolge:** (1) Querschnitts-Szenarien identifizieren – erledigt S112. (2) Page-Object-Interface definieren. (3) Bestehende Tests in die parametrisierte Suite überführen. (4) Implementierung extrahieren. (5) Szenarien umziehen + umtaggen + Tests umbenennen. (6) Import-Guard setzen. **(2) und (3) sind vor der zweiten Seite machbar und werden vorgezogen** – sie strukturieren nur Testcode und erzeugen keine verfrühte Abstraktion im Produktionscode. (4) bis (6) gehören an die zweite Seite; (5) reist mit (4), damit Testnamen nur einmal angefasst werden.

**Umsetzung (4)–(6) für den Rückgängig-Toast, mit der Vorgemerkt-Seite als zweiter Seite:** geteilter Hook `Client/src/hooks/useDeleteWithUndo.ts` (Wiederherstellen wartet auf ein noch laufendes Entfernen) und Komponente `Client/src/components/UndoToast.tsx`; Import-Guard in `Client/eslint.config.js` (Snackbar nur unter `src/components/`); die Lösch-/Rückgängig- und Pending-Szenarien stehen in `features/interaction.feature` (`@CROSS-interaction-undo`, `@CROSS-interaction-pending`), die Suite läuft über die Fähigkeits-Registry `Client/e2e/pages/interactionPages.ts`.

**Testnamen für Querschnitts-Szenarien:** `CROSS_<Domain>_<Typ>_…` bzw. `NFR_<Domain>_<Typ>_…`, in E2E- und Backend-Tests gleich – festgelegt in [Traceability](../process/e2e-testing.md#E2E-traceability).

**Verworfen:** *Szenario je Seite ohne geteilte Suite* – N-facher Aufwand, wächst mit jeder Seite und **entdeckt** Drift, statt ihn zu verhindern; genau das, was ADR-S103-1 für Navigation vermeiden wollte. *Konvention/Checkliste als alleinige Absicherung* – hängt daran, dass jemand liest und anwendet.

**Quellenlage (in S112 geprüft, mit unterschiedlichem Ergebnis):**
- *Shared Examples* – **belegt** (rspec.info): „Shared examples let you describe behaviour of classes or modules"; das Doku-Beispiel lässt eine Gruppe gegen `Array` **und** `Set` laufen. Das ist die Nachweis-Schicht unter ihrem etablierten Namen.
- *Architectural Fitness Function* – **belegt** (Thoughtworks Radar): „provides an objective integrity assessment of some architectural characteristics"; popularisiert in *Building Evolutionary Architectures*. Das ist die Umgehungsschutz-Schicht.
- *Page Object* – Definition **belegt** (martinfowler.com), die Verwendung als Parametrisierung für seitenübergreifende Testwiederverwendung jedoch **nicht**: Der Artikel behandelt das gegenteilige Anliegen. Diese Kombination ist eine Ableitung dieses Projekts, keine zitierbare Lehrmeinung.
- *„Contract Test"* wurde als Bezeichnung **verworfen** – Fowlers `ContractTest` prüft Test-Doubles gegen einen echten externen Service und meint etwas anderes.
- *Meszaros' „Abstract Test Case"* – **ungeprüft**, xunitpatterns.com ist nur über HTTP erreichbar.
---

## Offline-Sync-Strategie (US-306)

### ADR-S000-13: Offline-Sync-Strategie (US-306)

**Status:** Accepted
**Tags:** scope:feature, story:us-306, frontend:react, tooling:dependencies

**Entscheidung:** Service Worker via Workbox, IndexedDB für lokale Datenhaltung, Last-Write-Wins mit Nutzer-Transparenz als Konfliktlösung.

**Cache-Strategie:**
- Cache-First für Lesezugriffe
- Network-First mit Fallback für Schreiboperationen
- Background-Sync: Änderungen bei Reconnect synchronisieren

**Konfliktlösung:**
1. Jede Änderung bekommt einen Client-Timestamp
2. Bei Konflikt: Jüngerer Timestamp gewinnt + Toast "Deine Änderung wurde überschrieben. [Undo]"
3. Abhaken: kein Konflikt (deterministisch)
4. Additive Änderungen gewinnen über Delete/Reduce

**Polling:** Einkaufsliste prüft alle 3–5 Sekunden auf Server-Updates (nur wenn App im Vordergrund).

**Verworfen:** Merge-basierte Konfliktlösung – zu komplex für den MVP-Scope.

**Hinweis:** Service Worker funktioniert nur mit HTTPS (oder localhost in Dev).

---

## Test-Tooling Frontend

### ADR-S080-1: Testing-Library `jest-dom` + `user-event`

**Status:** Accepted
**Tags:** scope:cross-cutting, frontend:typescript, tooling:dependencies, testing:unit-test

**Entscheidung:** `@testing-library/jest-dom` und `@testing-library/user-event` als devDependencies. jest-dom registriert in `src/test/setup.ts` via `import '@testing-library/jest-dom/vitest'`.

**Begründung jest-dom:** DOM-aware Matcher (`toHaveValue`, `toBeInTheDocument` etc.) ersetzen Type-Casts wie `(el as HTMLInputElement).value` und liefern bei Fehlschlag das Element samt Ist-Wert statt nackter Primitiv-Diffs. Eigenbau (Vitest-`expect.extend` + Typdeklarationen + Diff-Ausgabe) liegt deutlich über 20 Zeilen und reimplementiert fehleranfällig den De-facto-Standard.

**Begründung user-event:** Simuliert vollständige Event-Sequenzen (`keydown→input→keyup` pro Zeichen) statt eines synthetischen Direkt-Setzens wie `fireEvent.change`. Deckt Bugs in Eingabe-Handlern auf, die `fireEvent` durchwinkt (disabled/readOnly-Felder, zeichenweise Filter-/Trim-Logik), erhöht die Stryker-Mutanten-Tötung auf Input-Pfaden und reduziert die Divergenz zu Playwright.

**Status der Pakete:** Beide aus der Testing-Library-Org (gleiche Maintainer wie das bereits genutzte `@testing-library/react`), aktiv gepflegt, kein `deprecated`-Flag, keine bekannte CVE (Snyk). jest-dom `6.9.1`, user-event `14.6.1`.

**Verworfen:** Status quo (Cast + `.value`, `fireEvent` für Eingaben) – dokumentierte Testschuld, schwache Fehlermeldungen, maskierte Handler-Bugs. Eigen-Matcher – Aufwand/Nutzen schlecht.

---

### ADR-S100-1: Autofokus im Dialog via `onEntered` – Fokus-Steal-Guard verworfen (nicht deterministisch testbar)

**Status:** Accepted
**Tags:** scope:feature, story:us-904, frontend:react, testing:stryker

**Kontext:** Der „Zutat anlegen"-Dialog soll beim Öffnen den Fokus aufs Name-Feld setzen (UX-Guideline Prinzip 8). `autoFocus` am TextField wird von echten Browsern ignoriert, weil MUIs Öffnen-Transition das Paper anfangs auf `visibility: hidden` setzt; der Fokus wird daher erst nach Transition-Ende via `slotProps.transition.onEntered` gesetzt.

**Entscheidung:** Der `onEntered`-Fokus wird **bedingungslos** gesetzt. Ein Guard „Fokus nur setzen, wenn der Nutzer nicht bereits ein Feld fokussiert hat" (gegen den theoretischen Race, dass extrem schnelles Tippen ins zweite Feld vor Transition-Ende durch den verzögerten Fokus zurückgerissen wird) wird **bewusst nicht** implementiert.

**Begründung:** Der Race ist real, aber (a) praktisch nicht auslösbar — beim Öffnen ist nichts fokussiert; um vor der ~225 ms-Transition ins zweite Feld zu tippen, müsste der Nutzer es erst fokussieren (Klick/Tab), was die Transition ohnehin überdauert; (b) der einzige bekannte Guard ist **nicht deterministisch testbar** — der „Guard-aus"-Mutant überlebt Stryker deterministisch (der Race ist timing-abhängig, kein Test zwingt das Verhalten reproduzierbar), was die 100%-Mutation-Disziplin (ADR-S041-8) bräche. Ungetesteter Band-Aid-Code über einem Timing-Race ist schlechter als die dokumentierte Akzeptanz.

**Verworfen:** Fokus-Steal-Guard (`if (document.activeElement?.tagName === 'INPUT') return`) — in Session 100 testweise gebaut und wieder entfernt: unerreichbarer `TEXTAREA`-Arm + deterministisch überlebender „Guard-aus"-Mutant. Wer ihn „hilfreich" wieder einbaut, bricht die 100%-Mutation-Disziplin.

**Testfolge:** Damit der verzögerte Autofokus die keystroke-basierten Komponenten-Tests nicht stört, warten diese vor dem ersten `user.type` auf den abgeschlossenen Autofokus (Helper `awaitDialogAutofocus` in `IngredientsPage.test.tsx`).

---

### ADR-S136-2: Frontend-Suppressionen: Daten-Default ohne Szenario, CSS-Klassennamen, Layout-Werte

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, frontend:react

**Entscheidung:** Drei wiederkehrende Mutanten-Klassen im Frontend werden unterdrückt; die Begründung im Kommentar nennt diese ADR.
- **Daten-Default, den kein Szenario fordert** (`data ?? []` hinter `useQuery`): `ArrayDeclaration`. In Tests liefert MSW immer Daten, der Default greift nur im Ladezustand. Fordert ein Szenario den Ladezustand, wird er dort getestet und die Suppression entfällt.
- **CSS-Klassennamen** (`className="…"`): `StringLiteral`. Tests prüfen Verhalten, keine Gestaltung; ein Test auf Klassennamen wäre Code ohne treibendes Szenario.
- **Feste Layout-Werte in `sx`** (`sx={{ justifyContent: 'flex-end' }}`): `ObjectLiteral`, `StringLiteral`. Gleicher Grund wie bei Klassennamen; jsdom berechnet kein Layout. Ein bedingter Wert (`planned ? 'a' : 'b'`) hat Verhalten und bleibt testpflichtig.

Syntax und Beispiele: [Stryker-Survivor: `= []` Default-Wert](../guidelines/coding-guideline-typescript.md#CGT-stryker-survivor-default), [CSS-className-Strings](../guidelines/coding-guideline-typescript.md#CGT-stryker-survivor-classname).

**Begründung:** Alle drei Klassen entstehen mit fast jeder neuen Seite (git: f1ff899, 834ad19) – eine Einzelfreigabe je Fall wäre Verwaltung ohne Erkenntnis ([Welcher Survivor bekommt welche Reaktion?](../process/tdd-process.md#TDD-survivor-entscheidung)).

**Verworfen:** Tests auf Klassennamen oder auf den Ladezustand ohne Szenario – prüfen nichts, was ein Nutzer fordert.

---

### ADR-S153-2: Frontend-Suppression: Query-Keys und Invalidierungs-Filter ohne sichtbare Folge

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, frontend:react

**Entscheidung:** Mutanten an einem Query-Key (`['recipes', id]` → `['', id]`) oder am Filter einer Invalidierung (`{ queryKey: … }` → `{}`) werden unterdrückt, wenn ihre einzige Folge andere Cache-Treffer oder zusätzliche Abrufe sind – die Anzeige bleibt gleich. Die Begründung im Kommentar nennt diese ADR.

**Grenze:** Ändert der Mutant, was angezeigt wird, ist er nicht äquivalent und braucht einen Test – etwa wenn eine Invalidierung die angezeigte Query nicht mehr trifft oder zwei Ansichten über einen gemeinsamen Key dieselben Daten lesen müssen. Beispiel: Die Mutanten am gemeinsamen Key `plannedRecipesKey` tötet der Test des Vormerkens.

**Begründung:** Die Klasse kehrt mit jeder Abfrage und jeder Mutation wieder, die eine Query invalidiert (Präfix des Detail-Keys, Filter nach dem Vormerken; das Aufheben einer Vormerkung invalidiert ebenso). Ein Test, der Abrufe zählt, prüft Netzwerkeffizienz, die kein Szenario fordert.

**Verworfen:** Tests auf die Zahl der Abrufe – Code ohne treibendes Szenario. Einzelfreigabe je Fall – Verwaltung ohne Erkenntnis.

---

### ADR-S144-3: Frontend-Suppression: Darstellung einer Feldmeldung, die jsdom nicht zeigt

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, frontend:react

**Entscheidung:** Zeigt ein Formular eine Server-Meldung am Feld (ADR-S090-1), werden zwei Mutanten-Klassen unterdrückt; die Begründung im Kommentar nennt diese ADR.
- **Reine Farbe des Fehlerzustands ohne Semantik** – z.B. `error` an einem `FormControl`, das nur die Legende rot färbt (eine Gruppe kennt kein `aria-invalid`): `ConditionalExpression`, `EqualityOperator`.
- **Meldungselement und seine Verknüpfung nur bei vorhandener Meldung** – `{message !== undefined && <FormHelperText …>}` und `aria-describedby={message === undefined ? … : …}`: Der Mutant „immer rendern / immer verknüpfen" erzeugt ohne Meldung ein leeres Element bzw. einen Verweis auf ein fehlendes Element; die zugängliche Beschreibung bleibt gleich, nur der Platz eines leeren Elements wäre sichtbar: nur `ConditionalExpression`. `EqualityOperator` und `LogicalOperator` blenden dagegen die vorhandene Meldung aus und werden von den Tests getötet – sie stehen nicht unter der Suppression.

Was eine Semantik trägt, wird getestet, nicht unterdrückt: der Text der Meldung, die zugängliche Beschreibung des Feldes und `aria-invalid` an einem Eingabefeld.

**Begründung:** Beide Klassen entstehen an jedem Feld, das eine Meldung zeigen kann – im Rezeptformular mit jedem Fehlerlauf von US-602 erneut. Farbe und Leerraum sind in jsdom nicht beobachtbar; ein Test darauf prüfte CSS-Klassen oder die DOM-Struktur, nicht Verhalten (dieselbe Abwägung wie ADR-S136-2 für Klassennamen). Eine Einzelfreigabe je Feld wäre Verwaltung ohne Erkenntnis ([Welcher Survivor bekommt welche Reaktion?](../process/tdd-process.md#TDD-survivor-entscheidung)).

**Verworfen:**
- **Meldungselemente immer rendern (leer ohne Meldung)** – kein Mutant mehr, aber ein leeres Element nimmt Platz ein, und die Legende bliebe ohne Fehlerfarbe – gegen den freigegebenen UI-Entwurf.
- **Tests auf Klassen wie `Mui-error` oder auf leere Elemente** – prüften die Implementierung, nicht, was der Nutzer sieht.

---

### ADR-S144-4: Stryker Frontend: `timeoutMS` 60000

**Status:** Accepted
**Tags:** scope:cross-cutting, testing:stryker, testing:mutation

**Entscheidung:** `Client/stryker.config.json` setzt `"timeoutMS": 60000` (Default 5000). Ein Mutant gilt erst als Timeout, wenn sein Testlauf die Basiszeit × Faktor plus 60 s überschreitet.

**Begründung:** Mit dem Default endeten Mutanten im Rezeptformular als Timeout, die keine Schleife erzeugen können (z.B. `error={…}` → `false`) – Stryker zählt Timeouts als erkannt, der Score stand bei 100 %. Derselbe Lauf mit 60000 ergab 0 Timeouts und 13 Survivors (US-602 run-8, gezielter Lauf auf `CreateRecipePage.tsx`). Die Komponententests mit `user-event` laufen pro Mutant deutlich länger, als die 5 s Zuschlag abdecken; ein Timeout war damit kein Beleg für eine erkannte Änderung.

**Verworfen:**
- **Default behalten** – der Score ist dann für Komponenten mit `user-event`-Tests nicht belastbar.
- **`timeoutFactor` statt `timeoutMS` erhöhen** – skaliert mit der gemessenen Basiszeit, die im Probelauf mit warmem Cache kürzer ausfällt als je Mutant; der feste Zuschlag ist im Experiment belegt, der Faktor nicht.
