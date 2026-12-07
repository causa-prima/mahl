# Railway-Oriented Programming (ROP) – C# Referenz

<!--
wann-lesen: Beim Schreiben von Endpoints oder Validierungsketten (.Bind()/.Map()/.MatchAsync()).
Voraussetzung: docs/guidelines/coding-guideline-csharp.md (Core-Regeln) bereits gelesen.
-->

<a id="ROP-fehlerbehandlung"></a>
## Railway-Oriented Programming (Fehlerbehandlung ohne Exceptions)

- Verwende `Result<T, TError>` (`Server/Types/Result.cs`, native C#-15-Union, ADR-S161-1), um Erfolgs- und Fehlerfälle explizit im Rückgabetyp zu deklarieren. `TError` ist ein benannter Fehlerfall des Konzepts (z.B. `IngredientNameError`, ADR-S120-1), kein Meldungstext – den erzeugt erst die API-Grenze (ADR-S051-2). `Error<string>` nur für technische Fehler beim Rekonstruieren aus der DB.
- Verwende `.Match(...)`, `.Switch(...)` und `.Bind(...)` für den Kontrollfluss. Vermeide klassische `if/else`-Blöcke, wo Pattern Matching oder Monaden-Verkettung möglich sind.

**`throw` ist eine Ausnahme – keine Regel:**
`throw` darf ausschließlich für nicht-behebbare technische Ausnahmezustände verwendet werden (z.B. uninitialisierter Value-Object-Zustand im Default-Konstruktor, Datenbankverbindung komplett ausgefallen). Domänen- und Validierungsfehler werden **immer** über `Result` mit typisiertem Fehlerfall zurückgegeben. Jedes `throw new` im Produktionscode ist ein Review-Pflichtpunkt und muss explizit kommentiert begründet werden. In Tests ist `throw`/`try/catch` erlaubt.

<a id="ROP-allgemein"></a>
### ROP – Allgemein (gilt für den gesamten Produktionscode)

| Kontext | Regel |
|---------|-------|
| Sync-Validierungsketten | MÜSSEN `.Bind()` / `.Map()` / `.MapError()` verwenden |
| Abschluss der Kette | MUSS mit `.Match()` oder `.MatchAsync()` enden |
| Async DB-Operationen | Dürfen *innerhalb* eines `.BindAsync()`-Lambdas early returns (`if/return`) nutzen – das Lambda ist eine abgeschlossene async Funktion, kein Orchestrierungsschritt |

**Im gesamten Produktionscode ausschließlich `.Match(ok => ..., err => ...)` oder `.MatchAsync(...)` verwenden** – kein Pattern Matching auf ein `Result` beim Aufrufer (Negativ-Beispiele):
```csharp
if (result is IngredientNameError error) return ...;   // ❌ imperativer Typtest
result switch { IngredientName n => ..., IngredientNameError e => ... }  // ❌ switch beim Aufrufer
```
Der Grund ist nicht nur Stil: Für jeden `switch` auf eine Union erzeugt der Compiler einen Ausweich-Zweig für den leeren Standardwert `default(Result<…>)`. `Match` kapselt ihn an einer Stelle samt Coverage-Ausnahme (ADR-S040-1); jeder weitere `switch` brächte ihn erneut, und das Branch-Coverage-Gate (100 %) meldet die Zeile.

**`Result` erzeugen: implizite Konvertierung**

Jeder Fall konvertiert implizit in die Union – ohne Konstruktor, ohne Cast:

```csharp
return recipe;                            // → Result<Recipe, RecipeError>
return RecipeError.NotFound;
return NotFoundProblem();                 // Fall vom Interface-Typ IResult: konvertiert ebenso
return valid ? value : UnitError.Empty;   // Ternary mit Zieltyp: beide Zweige konvertieren
```

**Bekannte Ausnahme:** Ein Lambda mit mehreren `return`-Statements verschiedener Typen lässt den Compiler `TOut` für `BindAsync` nicht inferieren → explizite Typargumente am Methodenaufruf: `.BindAsync<TIn, TOut, TError>(...)`.

<a id="ROP-result-iresult"></a>
### Result→IResult in Endpoints

Endpoints geben immer `IResult` zurück. `Result<T, TError>` ist ein internes Muster, dessen Fehlertyp am Endpoint per `MapError` auf `IResult` abgebildet wird – erst dort entsteht der Meldungstext:

```csharp
// ❌ Falsch – err ist der Fehlertyp der Kette, nicht IResult
return values.MatchAsync(ok => Results.Ok(ok), err => err);

// ✅ Richtig – MapError mit expliziten Typparametern bildet den Fehlertyp auf IResult ab
return values
    .MapError<IngredientValues, IReadOnlyList<FieldError>, IResult>(ValidationProblemFor)
    .MatchAsync(ok => Results.Ok(ok), err => err);
```

**Warum explizite Typparameter statt Cast `(IResult)...`?**
In realen Endpoints folgt auf `MapError` meist ein `BindAsync` mit mehreren `return`-Statements, bei dem der Compiler `TError` nicht inferieren kann (→ „Bekannte Ausnahme" oben). Die expliziten Typparameter lösen das Problem an beiden Stellen konsistent:

```csharp
// Referenz-Pattern (gekürzt aus IngredientsEndpoints.cs, CreateIngredient):
await dto.ToValues()   // Collect über IngredientName.Create / Unit.Create → Result<IngredientValues, IReadOnlyList<FieldError>>
    .MapError<IngredientValues, IReadOnlyList<FieldError>, IResult>(ValidationProblemFor)
    .Map(values => Ingredient.Create(IngredientId.New(), values.Name, values.BaseUnit))
    .BindAsync<Ingredient, IngredientDto, IResult>(async ingredient =>
    {
        // DB-Logik – if/return hier erlaubt (abgeschlossenes Lambda)
        try { await db.SaveChangesAsync(); }
        catch (DbUpdateException ex) when (/* Unique-Violation */)
        {
            // liefert Result<IngredientDto, IResult>
            return await SoftDeletedOrDuplicateConflict(dbType, ingredient, db);
        }
        return ingredient.ToDto(xmin); // DTO → implizite Konvertierung
    })
    .MatchAsync(
        created => Results.Created($"/api/ingredients/{created.Id}", created),
        error   => error);
```

<a id="ROP-value-or-throw"></a>
### Pre-validiertes Unwrap: `ValueOrThrowUnreachable()` (noch nicht implementiert)

> **Status: Muster, noch kein Code.** `ValueOrThrowUnreachable()` (und das hier ebenfalls erwähnte `ValueOrThrow(string)`) existieren in `Server/ResultExtensions.cs` **nicht** – sie sind das vorgesehene Muster für den ersten Fall, der ein pre-validiertes Unwrap in einer LINQ-Pipeline braucht. Wer den Helper zuerst benötigt: in `ResultExtensions.cs` anlegen und die Designentscheidung (zentralisierte Stryker-Suppression statt throw-Lambda) per ADR festhalten. Bis dahin gibt es keinen Aufrufer.

Wenn eine `Result<T, TError>`-Instanz in einer LINQ-Pipeline vorkommt und der Fehlerfall durch eine vorgelagerte Validierung nachweislich ausgeschlossen ist, soll ein gekapseltes `.ValueOrThrowUnreachable()` verwendet werden – **nicht** das rohe `.Match(r => r, _ => throw ...)`.

```csharp
// ❌ Verboten: throw-Lambda direkt im LINQ-Select
.Select(i => RecipeIngredient.Create(...).Match(r => r, _ => throw new InvalidOperationException("Unreachable.")))

// ✅ Ziel-Muster: ValueOrThrowUnreachable() aus ResultExtensions (erst anzulegen)
.Select(i => RecipeIngredient.Create(...).ValueOrThrowUnreachable())
```

Der Helper soll das Throw-Pattern sowie die Stryker-Suppression an einer einzigen Stelle kapseln. **Warum nicht `.Match(r => r, _ => throw ...)`?** Weil der throw-Pfad unreachable ist und Stryker ihn als Survivor markiert. Ein zentraler `ValueOrThrowUnreachable()` zentralisiert die Suppression – alle Aufrufer profitieren ohne eigene Suppression.

**Voraussetzung:** Die Inputs wurden bereits in einer `.Bind()`-Kette validiert. `ValueOrThrowUnreachable()` ist kein Ersatz für echte Fehlerbehandlung – nur für nachweislich unerreichbare Fehlerpfade.
