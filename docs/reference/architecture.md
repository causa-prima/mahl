# Architektur & Technische Patterns

<!--
wann-lesen: Beim Implementieren von Backend-/Frontend-Code, bei Architektur-Entscheidungen, beim Erstellen neuer Domain-Typen oder Endpoints
kritische-regeln:
  - Jedes Domänen-Konzept bekommt einen eigenen Typ – keine Primitive Obsession (string, int, Guid)
  - Fehler sind Rückgabewerte (Result), keine Exceptions – throw nur für technische Ausnahmen
  - Objekte sind nach Konstruktion unveränderlich (init, ImmutableList, readonly)
  - Create() nimmt nur Primitives oder Domain-Typen – niemals DTOs oder DbTypes
-->

<a id="ARC-inhalt"></a>
## Inhalt

| Abschnitt | Inhalt | Wann lesen |
|-----------|--------|------------|
| [Design Philosophy](#ARC-design-philosophy) | Die Kernprinzipien (Type-Driven Dev, ROP, Layer-Isolation, Immutability) – auch für Test-Code | Immer zuerst beim Einstieg in die Architektur |
| [Wie Regeln lesen](#ARC-regeln-lesen) | Guidelines ≠ absolute Gesetze; Abweichungen sofort kommunizieren und dokumentieren | Bei Unsicherheit über Regelauslegung |
| [Hexagonal Architecture](#ARC-hexagonal) | Ports & Adapters, Projekt-Visibility (public/internal), kein InternalsVisibleTo | Beim Anlegen neuer Projekte, beim Verstehen der Test-Strategie |
| [Tech Stack](#ARC-tech-stack) | Backend (.NET 11, Minimal APIs, EF Core 11), Frontend (React 19, MUI v7, Vite, React Query), DB (PostgreSQL) | Beim Einrichten der Umgebung oder Wahl neuer Abhängigkeiten |
| [Domain Modeling](#ARC-domain-modeling) | Make Illegal States Unrepresentable, Validation = Konstruktion, Dependency Rule, bestehende Typen (NonEmptyNormalizedString etc.) | Beim Erstellen neuer Domain-Typen oder Validierungslogik |
| [Endpoint-Pattern](#ARC-endpoint-pattern) | Dateistruktur für Minimal API Endpoints, EF Core Include-Pflicht | Beim Anlegen neuer Endpoints |
| [Projekt-Struktur](#ARC-projekt-struktur) | Verzeichnis-Layout: mahl.Infrastructure (public) / mahl.Server (internal) – strikt getrennt | Beim Anlegen neuer Dateien oder Projekte |
| [SKELETON-Phase: Scope-Constraints](#ARC-skeleton-constraints) | Was in der SKELETON-Phase bewusst nicht gebaut wird | Bevor Umfang über den Walking Skeleton hinaus wächst |
| [TDD-Prozess](#ARC-tdd) | Verweis auf `docs/process/tdd-process.md` (Red→Green→Refactor, Full State Assertion, Mutation Testing) | Beim Schreiben von Produktionscode oder Tests – TDD gilt für jeden Code-Zyklus |
| [Logging](#ARC-logging) | Ist-Stand (Framework-Standard, stdout), Verweis auf die Anforderungen, kein Logging sensitiver Daten | Beim Konfigurieren oder Erweitern von Logging |
| [API Errors](#ARC-api-errors) / [Auth](#ARC-auth) / [Git](#ARC-git-workflow) / [Bilder](#ARC-bilder) | Querschnittsthemen: Problem Details, Auth-Roadmap, Branch-Strategie, Dateispeicherung | Bei spezifischem Bedarf |

> **Wann lesen:** Beim Implementieren von Backend-/Frontend-Code, beim Schreiben von Tests, bei Architektur-Entscheidungen.

---

<a id="ARC-design-philosophy"></a>
## Design Philosophy

Dieser Codebase folgt vier übergreifenden Paradigmen, die für **alle** Code-Ebenen (Backend, Frontend, Tests) gelten. Die Details und Code-Beispiele stehen in den sprachspezifischen Richtlinien:

- **C# (Backend, Tests):** `docs/guidelines/coding-guideline-csharp.md`
- **TypeScript/React (Frontend):** `docs/guidelines/coding-guideline-typescript.md`

<a id="ARC-kernprinzipien"></a>
### Die Kernprinzipien

**Type-Driven Development / "Make Illegal States Unrepresentable"**
Primitive Typen (`string`, `int`, `number`) tragen keine Domänen-Semantik. Jedes Domänen-Konzept bekommt einen eigenen Typ (Value Object / Branded Type), der seine Invarianten selbst durchsetzt. Ein Wert, der diesen Typ hat, ist garantiert gültig – der Compiler erzwingt das.

**Railway-Oriented Programming (ROP)**
Fehler sind Rückgabewerte, keine Exceptions. Validierungsfehler und erwartbare Fehlerzustände werden über typisierte Ergebnis-Typen kommuniziert (`Result<T, <Konzept>Error>` in C# – benannter Fehlerfall, den Meldungstext erzeugt erst die API-Grenze, siehe [Regeln in den Domänentyp, Meldungen an die Grenze](../guidelines/coding-guideline-csharp.md#CGC-regel-meldungen-an-die-grenze); `Result<T, E>` via `neverthrow` in TypeScript). `try/catch` ist nur für echte technische Ausnahmezustände (Datenbank nicht erreichbar, Netzwerk-Ausfall) erlaubt.

**Layer-Isolation**
Jeder Layer schützt sich aktiv gegen fehlerhafte Daten aus benachbarten Layern. Die Domäne vertraut weder Request-Daten noch DB-Daten – `Create()` ist in beiden Pfaden (Write und Read) die einzige Einstiegsmethode. DB-Inkonsistenzen (z. B. durch manuelle Eingriffe oder Migrations-Fehler) werden im Read-Pfad als `Results.Problem()` (strukturiertes `application/problem+json`) zurückgegeben, nicht als unbehandeltes `throw`.

**Immutability**
Objekte und Collections werden nach der Konstruktion nicht verändert. Zustandsänderungen erzeugen neue Objekte. Das gilt für C# (`record`, `init`, `IImmutableList`) wie für TypeScript (`readonly`, `const`, kein direktes Mutieren von Arrays/Objekten).

<a id="ARC-test-code"></a>
### Gilt das auch für Test-Code?

Ja, mit pragmatischen Abschwächungen. Tests müssen **lesbar** und **wartbar** sein:
- Branded Types / Value Objects: ✅ auch in Tests verwenden
- ROP-Verkettung: ⚠️ `.unwrap()` / `._unsafeUnwrap()` in Tests erlaubt, wenn der Wert bekannt gültig ist
- `try/catch`: ✅ in Tests erlaubt (Test-Frameworks nutzen Exceptions bewusst)
- Immutability: ✅ Testdaten als `const`/`readonly` definieren

---

<a id="ARC-regeln-lesen"></a>
## Wie diese Regeln zu lesen sind

**Regeln sind starke Guidelines, keine absoluten Gesetze.** Wenn es sehr gute Gründe gibt, von einer Regel abzuweichen, ist das in Ordnung – aber:
- Die Entscheidung und Begründung **sofort kommunizieren** (an den Aufrufer: Mensch oder Agent), damit dieser ein Veto einlegen kann
- In `docs/history/adr.md` dokumentieren

**Hinter jeder Regel steckt ein allgemeines Problem**, nicht nur der beschriebene Spezialfall. Beispiel: "Keine direkten `new`-Konstruktoren" beschreibt das allgemeinere Problem *"Invarianten können nicht durchgesetzt werden, wenn Objekte unkontrolliert erstellt werden"*. Ein Agent soll dieses Problem verstehen und es auch in Fällen erkennen, die nicht explizit in den Beispielen stehen – nicht nur die Buchstaben der Regel befolgen, sondern ihren Geist.

---

<a id="ARC-hexagonal"></a>
## Hexagonal Architecture (Ports & Adapters)

Dieser Codebase folgt dem **Ports & Adapters**-Prinzip:

- **Eingehende Ports** (Driving Side): HTTP-Endpoints (`mahl.Server/Endpoints/`) – Anfragen von außen gelangen über diese Ports in die Domäne
- **Ausgehende Ports** (Driven Side): `MahlDbContext` (`mahl.Infrastructure`) – die Domäne kommuniziert mit der Infrastruktur über diesen Port

**Tests exercisen ausschließlich über Ports:**
- Kein direkter Zugriff auf Domain-Typen von Testcode (kein `InternalsVisibleTo`)
- Tests senden HTTP-Requests (eingehender Port) und prüfen DB-State via DbContext (ausgehender Port)
- Das ist Black-Box-Testing: Die Implementierung kann vollständig ausgetauscht werden, solange das Port-Verhalten gleich bleibt

<a id="ARC-projekt-visibility"></a>
### Projekt-Visibility

| Projekt | Sichtbarkeit | Inhalt |
|---------|-------------|--------|
| `mahl.Infrastructure` | `public` | `MahlDbContext`, `*DbType`-Klassen (EF Core Entities) |
| `mahl.Server` | vollständig `internal` | Endpoints, Domain-Typen, DTOs, alles andere |
| `mahl.Server.Tests` | Test-Only | Integration-Tests (via HTTP + DbContext, kein `InternalsVisibleTo`) |

Kein `InternalsVisibleTo` – das erzwingt, dass Tests ausschließlich über die öffentlichen Ports (HTTP + DbContext) zugreifen. Domain-Typen direkt zu instantiieren ist bewusst unmöglich gemacht.

---

<a id="ARC-tech-stack"></a>
## Tech Stack

### Backend
- **.NET 11.0 (STS)** – ASP.NET Core Web API, C# 15
- **Minimal APIs** – Endpoint-Pattern statt Controllers (`Server/Endpoints/`)
- **Entity Framework Core 11** mit **Npgsql** (PostgreSQL-Provider)
- **Logging** – Framework-Standard von ASP.NET Core, siehe [Logging](#ARC-logging)
- **OpenAPI** – API-Dokumentation via `Microsoft.AspNetCore.OpenApi` (built-in seit .NET 9, verfügbar unter `/openapi/v1.json` in Development; kein Swashbuckle erforderlich)

### Frontend
- **React 19** mit TypeScript
- **Material UI v7** (Material Design 3)
- **Vite** als Build-Tool
- **React Router v7** für Routing (Imports aus `react-router`, nicht `react-router-dom`)
- **Workbox** für Service Worker (PWA, offline – ab MVP)
- **React Query** für Daten-Caching

### Datenbank
- **PostgreSQL 18** via Docker Compose
- **Keine** PostgreSQL-spezifischen Features (JSONB, Arrays) in V1 – DB-Provider soll austauschbar bleiben
- Alle Queries über EF Core LINQ (kein Raw SQL außer Performance-kritisch)

### Deployment
- Docker & Docker Compose (self-hosted)
- Backend liefert React-Build-Output als statische Dateien aus `Server/wwwroot/`

---

<a id="ARC-domain-modeling"></a>
## Domain Modeling: "Make Illegal States Unrepresentable"

Gilt für C# und TypeScript gleichermaßen.

Für jedes Domänen-Konzept existiert ein eigener Typ, der seine Invarianten selbst durchsetzt. Ist ein Wert dieses Typs vorhanden, ist er garantiert gültig – der Compiler erzwingt das.

- **Factory Function = Validierung:** Gibt entweder ein gültiges Objekt oder einen Fehler zurück – keine separate Validierungs-Schicht. Fehlerfall im Endpoint/Handler → HTTP 400.
- **Dependency Rule:** Factory Functions nehmen Domain-Typen oder Primitives – niemals DTOs, API-Response-Typen oder DB-Entities. Mapping findet im Endpoint-Layer statt.
- **Cross-Entity-Constraints** (Uniqueness etc.) können nicht im Typ ausgedrückt werden → expliziter Check im Endpoint-Layer.
- **Result-Typen als Bausteine:** `Result<T, TError>` (C#) / `Result<T, E>` (TypeScript) sind Bausteine, kein Ersatz für eigene Domain-Typen. Je mehr Semantik ein Konzept trägt, desto eher verdient es einen eigenen Typ.
- **Domänentyp ≠ Constraint-Typ:** Ein **Constraint-Typ** ist ein Prädikat über einer Repräsentation (feldagnostisch, wiederverwendbar); ein **Domänentyp** ist eine Rolle in der Fachsprache und *benutzt* Constraint-Typen als Baumaterial. Nur der Domänentyp erfüllt „ein eigener Typ je Domänen-Konzept" oben – ein Constraint-Typ in einer Signatur leckt ein Implementierungsdetail. Fünf Regeln dazu (Domänentyp = Schnittstelle, Constraint-Typ = Implementierung; Rolle ≠ Typ; Verwechslungsschutz ist Nebenprodukt; Abwesenheit ist keine Einschränkung; Regeln in den Typ, Meldungen an die Grenze) kanonisch in `docs/guidelines/coding-guideline-csharp.md` [die Regeln dazu](../guidelines/coding-guideline-csharp.md#CGC-domaenentyp-regeln). Dort sind sie für C# ausformuliert; die TypeScript-Seite ist noch nicht darauf nachgezogen (siehe `docs/open-questions.md`).
- **Immutability:** Objekte sind nach Konstruktion unveränderlich (C#: `init`-Properties; TypeScript: `readonly`, Spreading statt Mutation).

Implementierungsdetails & Code-Beispiele:
- C#: [Primitive Obsession](../guidelines/coding-guideline-csharp.md#CGC-primitive-obsession) (Domänentyp/Constraint-Typ) und [Domain-Typen](../guidelines/coding-guideline-csharp.md#CGC-domain-typen) (Domain-Typen, kanonisches Beispiel)
- TypeScript: [Branded Types](../guidelines/coding-guideline-typescript.md#CGT-branded-types) und [Railway-Oriented Programming](../guidelines/coding-guideline-typescript.md#CGT-rop)

---

<a id="ARC-endpoint-pattern"></a>
## Endpoint-Pattern

Jede Endpoint-Gruppe ist eine separate Datei in `Server/Endpoints/`:

```csharp
// Server/Endpoints/IngredientsEndpoints.cs
public static class IngredientsEndpoints
{
    public static void MapIngredientsEndpoints(this WebApplication app)
    {
        app.MapGet("/api/ingredients", async (MahlDbContext db) => { ... })
           .WithTags("Ingredients");

        app.MapPost("/api/ingredients", async (...) => { ... })
           .WithTags("Ingredients");
    }
}

// Server/Program.cs
app.MapIngredientsEndpoints();
app.MapRecipesEndpoints();
// ...
```

**EF Core:** Kein Lazy Loading – immer explizites `Include()` verwenden.

---

<a id="ARC-projekt-struktur"></a>
## Projekt-Struktur

```
Infrastructure/                   EF Core – public (eigenes Projekt)
  DatabaseTypes/                  *DbType-Klassen (EF Core Entities, public)
  Migrations/                     EF-Migrationen (erzeugt)
  MahlDbContext.cs                DbContext (public)
  XminExtensions.cs, …            Modellkonfiguration und Plumbing – Allowlist in qa-check (ADR-S166-3)

Server/                           Server-Logik – vollständig internal
  Domain/                         Domain-Typen (internal by default)
  Dtos/                           Request/Response-DTOs (internal)
  Endpoints/                      Minimal API Endpoints + file-level Mappings (internal)

Server.Tests/                     Integration-Tests (kein InternalsVisibleTo)
  Helpers/                        TestWebApplicationFactory, EndpointsTestsBase
```

**Strict separation:**
- `Infrastructure`: Nur EF Core Entities, Migrationen, DbContext mit Modellkonfiguration und Plumbing für Migration und Tests – keine Domain-Typen, keine Endpoints, keine Logik, die Endpoints ausführen. Es wird nicht mutiert; `qa-check --layer backend` bricht bei jeder anderen Datei ab (ADR-S166-3)
- `Server`: Referenziert `Infrastructure` für DbContext; alle eigenen Typen sind `internal`
- `Server.Tests`: Greift nur auf HTTP-Ports und `MahlDbContext` zu – nie direkt auf `internal`-Typen

Shared-Typen (`NonEmptyNormalizedString`, `NonEmptyList<T>`, etc.) liegen in `Server/Types/` und sind ebenfalls `internal`.

---

<a id="ARC-skeleton-constraints"></a>
## SKELETON-Phase: Scope-Constraints

Diese Constraints gelten nur für die **SKELETON-Phase**. Sie rahmen was implementiert wird und verhindern Over-Engineering vor dem MVP.

| Constraint | Details |
|------------|---------|
| **AlwaysInStock hat keine Wirkung** | Das Feld existiert in der DB (Vorbereitung für US-906), wird aber im SKELETON nicht ausgewertet. Die Einkaufslisten-Generierung ignoriert es. |
| **Kein PUT /api/ingredients** | Edit-UI und Rename-Endpoint sind MVP (US-614-analog). Im SKELETON ist nur POST/GET/DELETE + restore. |
| **Vormerkungen ohne Datumslogik** | Kein `PlannedDate`, keine Kalender-Zuordnung. Die Vormerkungen sind eine flache Liste ohne zeitliche Strukturierung, adressiert über die Rezept-ID (ADR-S153-1). |
| **Shopping-List-Generierung: Delete+Recreate** | Beim `POST /api/shopping-list/generate` werden alle bestehenden Items gelöscht und neu berechnet. Kein Diff/Delta, kein Tracking welche Zutat aus welchem Rezept. AlwaysInStock-Filter inaktiv. |
| **Alle Listen alphabetisch nach Name sortiert** | `GET /api/ingredients` und `GET /api/recipes` geben ihre Einträge alphabetisch nach Name/Titel zurück. |

<a id="ARC-db-inkonsistenz"></a>
### DB-Inkonsistenz: Listen vs. Einzel-Endpoints

Verhalten wenn `Create()` einen DB-Datensatz nicht rekonstruieren kann (z.B. durch manuelle DB-Eingriffe oder fehlgeschlagene Migrationen):

- **Listen-Endpoints** (z.B. `GET /api/ingredients`, `GET /api/recipes`): Korrupte Einträge werden **übersprungen** und der Fehler geloggt. Die Liste enthält nur konsistente Einträge — kein 500.
- **Einzel-Endpoints** (z.B. `GET /api/ingredients/{id}`, `GET /api/recipes/{id}`): `500 Internal Server Error`, `Content-Type: application/problem+json`, Body: `{ "detail": "DB inconsistency in {Entity} #{id}: {Fehlermeldung}", "traceId": "..." }`.

---

<a id="ARC-tdd"></a>
## TDD-Prozess (verbindlich)

> Vollständige Beschreibung: **`docs/process/tdd-process.md`**

TDD gilt für **jeden Produktionscode** (Features, Bugfixes, Refactorings) – nicht nur für Tests. Jede Änderung durchläuft Red → Green → Refactor. Tests nach der Implementierung schreiben ist **kein TDD**.


<a id="ARC-logging"></a>
## Logging

Das Backend konfiguriert kein eigenes Logging. Es gilt der Standard aus `WebApplication.CreateBuilder`:
Console-Provider, Ausgabe auf stdout. Was geloggt werden muss und wohin, regelt
[Observability](../process/nfr.md#NFR-observability) – insbesondere: Ausgabeziel ist stdout, Persistenz
und Rotation verantwortet die Laufzeitumgebung, nicht die Anwendung. Serilog ist kein MVP-Scope
(ADR-S054-7).

Keine sensitiven Daten loggen (Passwörter, etc.).

---

<a id="ARC-api-errors"></a>
## API Error Handling

- Backend: **ASP.NET Core Problem Details (RFC 7807)** für alle Fehler
- Frontend: Einheitliche Fehlermeldungen via **MUI Snackbar**

---

<a id="ARC-auth"></a>
## Authentifizierung

- **SKELETON:** Keine Auth (Hardcoded User oder ohne)
- **MVP:** ASP.NET Core Identity + JWT
- **User-Tracking:** `CreatedBy`, `ModifiedBy` auf Entities (ab MVP)
- **Esser-Profile vs. System-User:** System-User = technische Logins; Esser-Profile = fachliche Entität für Bewertungen

---

<a id="ARC-git-workflow"></a>
## Git-Workflow

```
main        Produktionscode
develop     Entwicklungsbranch
feature/us-301-intelligent-article-capture   Feature-Branches
```

**Commit-Format:** `US-301: Implement intelligent article search`

---

<a id="ARC-bilder"></a>
## Bilder & Dateispeicherung

- Rezept-Quell-Bilder: `Server/wwwroot/uploads/recipe-sources/{recipeId}/original.jpg`
- **Nicht** in der Datenbank speichern
- Backup: `pg_dump` (DB) + `tar` (Filesystem)
