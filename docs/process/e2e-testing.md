# E2E Testing & BDD/Gherkin

<!--
wann-lesen: Beim Schreiben von Feature-Specs und E2E-Tests, beim Verstehen der Outside-In ATDD Reihenfolge, beim Setup des Spec-driven Quality Gates
kritische-regeln:
  - Reihenfolge immer: Gherkin (rot) → Akzeptanztest (rot; E2E, nur nach festgestellter E2E-Unmöglichkeit tiefer) → je Schicht Test (rot) → Code (grün); Schicht-Reihenfolge legt implementing-scenario fest
  - Testebene eines Szenarios: erst prüfen, ob E2E geht – die Liste der Gründe gilt erst danach (E2E-testebene)
  - Kein Backend- oder E2E-Test ohne darüberliegendes Gherkin-Szenario
  - Jedes Szenario trägt @US-ID-Tag (z.B. @US-101)
  - Spec darf nicht nachträglich angepasst werden, um die Implementierung zu bestätigen
-->

<a id="E2E-inhalt"></a>
## Inhalt

| Abschnitt | Inhalt | Wann lesen |
|-----------|--------|------------|
| [Outside-In ATDD](#E2E-outside-in) | Double-Loop TDD, Reihenfolge, Regeln | Vor dem Start jeder User Story |
| [BDD/Gherkin](#E2E-bdd-gherkin) | Feature-Dateien, Given/When/Then, Tags, Namenskonventionen | Beim Schreiben von Feature-Specs |
| [Quality Gate](#E2E-quality-gate) | @US-ID-Tags, CI-Validator, Spec-driven Checklist | Beim Setup von CI oder beim Review |
| [E2E-Treue](#E2E-treue) | Konfigurations-Parität zu Produktion, Mocking-Politik, Test-Support-Endpoints | Bevor ein Fehlerzustand in E2E hergestellt wird |
| [Assertion-Tiefe](#E2E-assertion-tiefe) | Was E2E-Tests prüfen (und was nicht), Full State Assertion | Beim Schreiben von E2E-Test-Steps |
| [Traceability](#E2E-traceability) | Bidirektionale Spec↔Test-Verlinkung, Test-Audit | Bei jedem Code-Review |

---

<a id="E2E-outside-in"></a>
## Outside-In ATDD

Reihenfolge, Double-Loop-Diagramm und Regeln: → `docs/process/tdd-process.md` (Sektion "[Outside-In ATDD / Double-Loop TDD](tdd-process.md#TDD-outside-in)")

---

<a id="E2E-bdd-gherkin"></a>
## BDD/Gherkin

Feature-Dateien liegen im Verzeichnis `features/` (Projekt-Root-Level).

```gherkin
# features/recipes.feature
@US-201
Feature: Rezepte verwalten

  @US-201-happy-path
  Scenario: Neues Rezept anlegen
    Given ich bin angemeldet
    When ich ein Rezept mit gültigem Namen und gültigen Zutaten anlege
    Then wird das Rezept erfolgreich gespeichert
    And ich kann das neue Rezept in der Rezeptliste sehen

  @US-201-error
  Scenario: Rezept mit leerem Namen anlegen schlägt fehl
    Given ich bin angemeldet
    When ich ein Rezept ohne Namen anlege
    Then erhalte ich eine Fehlermeldung, dass der Name nicht leer sein darf
    And die Rezeptliste bleibt unverändert
```

Die Step-Definitionen (z.B. `When ich ein Rezept … anlege`) werden im Test-Code auf konkrete HTTP-Calls gemappt – die Spec selbst bleibt fachlich lesbar, technische Details (Route, Statuscode) stehen nur im Step-Code.

<a id="E2E-tag-konventionen"></a>
### Tag-Konventionen

| Tag | Ebene | Bedeutung |
|-----|-------|-----------|
| `@US-NNN` | Feature | User Story ID – alle Szenarien des Features gehören zu dieser Story |
| `@US-NNN-happy-path` | Szenario | Erfolgreicher Standardpfad |
| `@US-NNN-error` | Szenario | Fachlicher Fehlerfall (400/409/422) |
| `@US-NNN-edge-case` | Szenario | Grenzfall / Sonderverhalten |
| `@NFR-<domain>` | Feature | Querschnittliche NFR-Feature-Datei (z.B. `@NFR-resilience`) |
| `@NFR-<domain>-<typ>` | Szenario | NFR-Szenario nach Fehler-Typ (z.B. `@NFR-resilience-network`) |
| `@CROSS-<domain>` | Feature | Querschnittliche **funktionale** Feature-Datei, nicht an eine einzelne US gebunden (z.B. `@CROSS-navigation`) |
| `@CROSS-<domain>-<typ>` | Szenario | CROSS-Szenario nach Typ (z.B. `@CROSS-navigation-ingredients-to-recipes`) |

NFR-Features haben keine US-ID. Der CI-Validator behandelt `@NFR-*`-Tags als eigene Klasse – Traceability-Pflicht gilt analog: jedes `@NFR-*`-Szenario braucht einen grünen E2E-Test.

**`@CROSS-*` vs. `@NFR-*`:** Beide sind Feature-Tags ohne US-ID und unterliegen derselben Traceability-Pflicht. Unterschied: `@NFR-*` beschreibt nicht-funktionale Eigenschaften (Resilienz, Performance); `@CROSS-*` beschreibt funktionales Verhalten, das mehrere Stories/Seiten verbindet und deshalb keiner einzelnen US-Feature-Datei gehört (z.B. Navigation zwischen Seiten). Grund für die eigene Datei statt Verteilung auf die beteiligten Entitäts-Features: bestehende Feature-Dateien müssten sonst nachträglich angepasst werden, sobald eine neue Seite hinzukommt (ADR-S103-1).

---

<a id="E2E-quality-gate"></a>
## Quality Gate

<a id="E2E-spec-driven-checklist"></a>
### Spec-driven Checklist

Der CI-Validator prüft bidirektionale Traceability:
- **Spec→Test**: Jedes Szenario mit `@US-ID`-Tag hat einen grünen Akzeptanztest – einen E2E-Test, oder nach festgestellter E2E-Unmöglichkeit einen Test auf tieferer Ebene ([Testebene eines Szenarios](#E2E-testebene))
- **Test→Spec**: Jeder E2E-Test referenziert einen existierenden `@US-ID`-Tag

Ein Feature gilt erst als „Done", wenn sein Gherkin-Szenario grün ist.

<a id="E2E-metriken-gates"></a>
### Metriken & Gates

- **Branch/Line-Coverage**: 100% projektübergreifend (alle Schichten: Backend + Frontend + Infrastructure)
- **Mutation Score**: 100% (Stryker.NET / Stryker-JS) – Umgang mit Survivors: [Welcher Survivor bekommt welche Reaktion?](tdd-process.md#TDD-survivor-entscheidung)
- **Kein separater Coverage-Gate für E2E allein** – der E2E-Gate ist die Spec-Traceability (alle @US-ID-Szenarien grün)

---

<a id="E2E-treue"></a>
## E2E-Treue: Konfiguration & Mocking

**Konfiguration (ADR-S112-2):** Die E2E-Umgebung erbt die Produktions-Konfiguration. Alles Gemeinsame steht in `appsettings.json`; umgebungsspezifische Dateien enthalten **nur** pfad-artige Abweichungen (Connection-String, Log-Ziele). Jede weitere Abweichung braucht eine Begründung mit ADR-Bezug – ein Test prüft die Schlüssel gegen eine Allow-Liste. Umgebungsnamen sind ebenfalls allow-gelistet: Die App bricht beim Start ab, wenn sie unter einem unbekannten `EnvironmentName` läuft, und dieselbe Liste treibt die Umgebungs-Aufzählung in den Fehlerpfad-Tests.

**Mocking (ADR-S112-3): In E2E wird nichts gemockt, soweit möglich.**

- Fehlerzustände werden **real ausgelöst**, nicht als Antwort fabriziert. `route.fulfill()` ist kein Normalfall.
- `page.route` mit `route.continue()` (Verzögerung einer echten Anfrage, z.B. um ein Pending-Fenster beobachtbar zu machen) ist davon unberührt – es wird nichts erfunden.
- **Test-Support-Endpoints** (E2E-only, gegatet wie `/api/test/reset`) sind zulässig, wenn die realen Alternativen unverhältnismäßig wären. Muster für Serverfehler: out-of-band scharfstellen (`POST /api/test/fault` mit einem Matcher), danach ganz normal bedienen – der nächste passende Request wirft in der echten Pipeline. Das Frontend ruft nie einen Test-Endpoint auf.
- **Vorbedingung in Produktion realistisch, im E2E-Harness aber nicht echt herstellbar?** Dann **nicht** fälschen, sondern eine Ebene tiefer nachweisen: als Akzeptanztest auf tieferer Ebene ([Testebene eines Szenarios](#E2E-testebene)), ausweispflichtig per `// Ebene:`-Zeile. „Lässt sich in E2E nicht herstellen" ist kein Freibrief zum Mocken in E2E.

---

<a id="E2E-assertion-tiefe"></a>
## Assertion-Tiefe

E2E-Tests prüfen **beobachtbares Verhalten**, nicht Implementierungsdetails:

| ✅ Prüfen | ❌ Nicht prüfen |
|----------|----------------|
| HTTP Status Code | Interne Domain-Typen |
| Response-Body (JSON-Struktur und Werte) | Welche Klasse intern verwendet wurde |
| DB-State nach Write-Operation (Full State) | Implementierungsdetails |
| Fehlermeldung im Response-Body | Stack Traces |

**Full State Assertion gilt auch in E2E-Steps:**
- Nach mutierenden Operationen: gesamten DB-Zustand prüfen (nicht nur einzelne Properties)
- Nach Fehler: DB-Zustand muss dem Ausgangszustand entsprechen

Vollständige Full-State-Assertion-Regeln: `docs/process/tdd-process.md` Abschnitt "[Pflicht: Full State Assertion](tdd-process.md#TDD-full-state-assertion)".

<a id="E2E-sichtbares-signal"></a>
### Sichtbares Signal statt Proxy-Attribut

Fordert ein Szenario ein **user-sichtbares** Signal („markiert", „hervorgehoben", „ausgegraut"),
prüfe das sichtbare Signal selbst – nicht nur das zugrunde liegende Attribut, das es *technisch*
erzeugt. Beispiel: „Pflichtfeld ist markiert" → den sichtbaren Asterisk im Label prüfen
(`toContainText('*')`), nicht allein die `required`-Property. Die Attribut-Assertion darf als
**Zusatz** die Semantik/a11y absichern (und tötet den „Attribut-entfernt"-Mutanten), ersetzt aber
nicht die Prüfung dessen, was der Nutzer tatsächlich sieht: entkoppelt ein Refactor Attribut und
Anzeige (z.B. CSS-Klasse statt Framework-Default), fiele eine reine Attribut-Assertion nicht auf.

<a id="E2E-rollen-queries"></a>
### Rollen-Queries bei offenem Dialog/Overlay

Ein offener MUI-`Dialog` setzt `aria-hidden` auf den restlichen DOM-Baum. Playwrights rollenbasierte Locators ignorieren versteckte Elemente per Default und finden Hintergrund-Inhalt dann **scheinbar grundlos** nicht. Müssen bei offenem Dialog/Overlay Hintergrund-Elemente über ihre Rolle abgefragt werden (z.B. die Liste hinter einem „Anlegen"-Dialog), `{ includeHidden: true }` setzen: `page.getByRole('listitem', { includeHidden: true })`. (Pendant für Komponententests: `coding-guideline-typescript.md`, `{ hidden: true }`.)

---

<a id="E2E-traceability"></a>
## Traceability

<a id="E2E-bidirektionale-verlinkung"></a>
### Bidirektionale Verlinkung

Gherkin ist **dokumentarisch** (keine SpecFlow-Ausführung). Playwright ist der ausführbare äußere Loop.

```
Gherkin-Szenario (@US-201-happy-path)
  └─ Playwright E2E-Test (trägt @US-201-happy-path im describe/test-Namen: US201_HappyPath_...)
       └─ Backend-Integration-Test (Testname: US201_HappyPath_Create_ValidData_Returns201)
```

Alle drei Ebenen tragen denselben Identifier – das ermöglicht direktes Grep (`US201_HappyPath`) über alle Schichten.

**Per-Szenario-Link (Pflicht):** Da die `@US-…`-Tags nur Kategorie-Ebene sind (nicht pro Szenario eindeutig), trägt jeder Playwright-Testfall zusätzlich `// Szenario: <exakter Gherkin-Titel>` direkt über dem `test(`. Dieser Kommentar ist der maschinelle Spec↔Test-Link (DONE-Erkennung, `next_run.py`). Präsenz/Gültigkeit/Eindeutigkeit erzwingt der Poka-Yoke-Hook `check-e2e-scenario-ref.py`; Mechanik & Details: ADR-S041-7.

**Testname-Format Backend:** `USxxx_ScenarioType_MethodName_Szenario_ErwartetesErgebnis`

`ScenarioType` = Gherkin-Tag-Suffix des Primär-Szenarios (das den Test im inneren ATDD-Loop erzwungen hat): `HappyPath`, `Error`, `EdgeCase`. Bei mehreren Szenarien, die dasselbe Verhalten exercisen: Primär-Szenario taggen, kein Mehrfach-Tagging.

**Querschnitts-Szenarien (`@CROSS-<domain>-<typ>`, `@NFR-<domain>-<typ>`):** Statt `USxxx_ScenarioType` steht `CROSS_<Domain>_<Typ>` bzw. `NFR_<Domain>_<Typ>` vorn, `<Typ>` in PascalCase aus dem Szenario-Tag (`@CROSS-text-invisible-only` → `CROSS_Text_InvisibleOnly_CreateIngredient_…`) – in E2E- und Backend-Tests gleich, damit ein Grep beide Schichten findet.

**Pflicht:** Kein Backend-Integrationstest ohne erkennbare Szenario-Zuordnung (US-Tag + ScenarioType, bei Querschnitts-Szenarien das `CROSS_`/`NFR_`-Präfix oben). Neue Komponenten- und Integrationstests nennen zusätzlich ihre Spec per `// Szenario:` (bei Grundrissen `// Beispiel:`), erzwungen vor dem Schreiben – [Spec-Verweis über jedem neuen Test](tdd-process.md#TDD-spec-verweis).

> **Ausnahme (ADR-S106-3):** Querschnitts-**Protokoll-/Infra-Tests** (ETag/If-Match-Mechanik, POST-liefert-ETag) und **Stryker-blinde Invarianten-Tests** (Reihenfolge-/Prioritäts-Pins, die kein Mutant fängt) haben per Definition kein treibendes Szenario → **kein US-Tag**. Sie MÜSSEN per Kommentar als solche ausgewiesen sein (welche ADR / welche Invariante). Alles andere ohne Szenario bleibt eine Outside-In-Verletzung.

<a id="E2E-testebene"></a>
### Testebene eines Szenarios

Jedes Szenario hat **genau einen Akzeptanztest**, der es 1:1 nachbildet. **Standard ist E2E.** Die Ebene legt der Haupt-Thread im Architektur-Check von `implementing-scenario` je Szenario fest, in zwei getrennten Schritten:

1. **Geht es als E2E-Test?** Die Frage wird mit den Mitteln aus [E2E-Treue](#E2E-treue) beantwortet – echte Fehler auslösen, eine echte Anfrage per `route.continue()` verzögern, bei Bedarf einen Test-Support-Endpoint bauen. Ist die Antwort ja, wird es E2E – auch wenn eine tiefere Ebene schneller oder einfacher wäre. **Laufzeit und Aufwand sind nie ein Grund.**
2. **Erst wenn feststeht, dass es nicht geht,** wird der Grund benannt, und zwar aus dieser geschlossenen Liste:
   - **nicht deterministisch über die Oberfläche herstellbar** – Timing, eine ausstehende Antwort, deren Ausgang der Test bestimmen muss;
   - **bräuchte einen Eingriff, den das Produkt nicht hat** – Uhr stellen, Serverzustand setzen, Antworten vertauschen;
   - **Abwesenheit über Zeit** – „erscheint nie", „bleibt aus".

Die Liste ist **kein Kriterium dafür, ob E2E geht.** Sie wird erst herangezogen, wenn das entschieden ist; sonst wird sie zum Anreiz, ein E2E-fähiges Szenario tiefer zu testen.

**Kennzeichen im Test:** eine eigene Zeile direkt unter der `// Szenario:`-Zeile (bei einem Grundriss steht `// Beispiel:` danach):

```ts
// Szenario: Ein zweiter Tipp während der laufenden Anfrage bleibt wirkungslos
// Ebene: Komponente – die Antwort muss ausstehen, solange der Test tippt
it('US303_EdgeCase_…', async () => {
```

`Ebene` ist `Komponente` (Frontend) oder `Integration` (Backend), dahinter Gedankenstrich und Grund. Die Zeile steht nur am Akzeptanztest; weitere Tests desselben Szenarios verweisen mit bloßem `// Szenario:` und sind Unterbau. **Kein Szenario wird auf zwei Ebenen verteilt:** Ist ein Teil E2E-fähig, wird das Szenario im Workshop geteilt.

**Was die Zeile bewirkt:** `next_run` (und damit Session-Agenda und Tracker-Anker) zählt das Szenario als umgesetzt. Die Form prüft `check-test-spec-ref` beim Schreiben; `check-e2e-scenario-ref` verhindert, dass ein Feature-Edit den Verweis verwaisen lässt oder ein Szenario zusätzlich einen E2E-Test bekommt; `next_run --check` prüft den Bestand (Titel vorhanden, nicht doppelt, nicht zugleich E2E). Ob E2E wirklich ausscheidet, prüft der `test-quality-auditor` bei jeder Abweichung, und die Commit-Nachricht nennt sie. Entscheidung: ADR-S041-7 (Addendum S169).

<a id="E2E-test-audit"></a>
### Test-Audit (Teil jedes Reviews)

Bei jedem Code-Review prüfen:
- Trägt jeder neue E2E-Test mindestens einen `@US-ID`-Tag (bei Querschnitts-Szenarien das `CROSS_`/`NFR_`-Präfix)?
- Hat jedes neue Gherkin-Szenario einen grünen Akzeptanztest? Steht er unterhalb von E2E: Scheidet E2E wirklich aus – mit den Mitteln aus [E2E-Treue](#E2E-treue), unabhängig vom Grund in der `// Ebene:`-Zeile?
- Stimmt das Szenario noch mit dem implementierten Verhalten überein (kein Silent Drift)?
- Gibt es Backend- oder E2E-Tests ohne darüberliegendes Gherkin-Szenario? → Outside-In-Verletzung
- Wurden nur Tests angelegt, die das Szenario wirklich fordert? Kein Gold-Plating in Tests (YAGNI gilt auch für Tests)

Test-Audit-Checkliste: `docs/process/review-checklist.md` Abschnitt "[Test-Audit](review-checklist.md#RCL-test-audit)".
