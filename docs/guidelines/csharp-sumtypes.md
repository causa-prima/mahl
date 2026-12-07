# Sum Types / Discriminated Unions – C# Referenz

<!--
wann-lesen: Beim Modellieren neuer Domain-Typen mit Zustandsvarianten (z.B. RecipeSource, Quantity).
Voraussetzung: docs/guidelines/coding-guideline-csharp.md (Core-Regeln) bereits gelesen.
-->

<a id="SUM-sum-types"></a>
## Sum Types / Discriminated Unions

Modelliere verschiedene Zustände immer als distinkte Typen (ADTs), niemals als Flag-Kombinationen. Dies gilt für alle Arten von Zustandsunterscheidungen:

**Verbotene Muster:**
```csharp
bool IsEmpty;              // ❌ Boolean-Flag
string Status;             // ❌ String-basierter Zustand
bool HasError; string? ErrorMessage;  // ❌ inkonsistente Flag+Nullable-Kombination
MyType? Value;             // ❌ null als impliziter Sonderzustand (in Domain-Typen verboten)
decimal? Quantity;         // ❌ null als "nach Geschmack" – stattdessen eigener Summentyp

// ❌ Öffentliche Subtypen – Consumer kann switch ohne Exhaustiveness-Garantie schreiben,
//    externe Subtypen definieren und Subtypen direkt konstruieren
public abstract record RecipeSource;
public sealed record UrlSource(...) : RecipeSource;
public sealed record NoSource : RecipeSource;
```

**Korrekte Modellierung:**

**Variante A – verschachtelte `private` Subtypen (Standard):**

Der Basistyp ist ein `closed record` (Regeln unten), Subtypen sind `private sealed record` innerhalb des Basistyps. Transitionen, die neue Subtypen erzeugen müssen, sind Methoden auf dem Basistyp. Lesende Operationen können als Extension Methods in derselben Datei leben.

```csharp
// Server/Domain/RecipeSource.cs
internal closed record RecipeSource
{
    private RecipeSource() { }  // nur verschachtelte Subtypen (stärkste Kapselung)

    private sealed record UrlCase(NonEmptyNormalizedString Url) : RecipeSource;
    private sealed record NoSourceCase : RecipeSource;

    public static RecipeSource FromUrl(NonEmptyNormalizedString url) => new UrlCase(url);
    public static RecipeSource None { get; } = new NoSourceCase();

    // Match<T> ist public für Wert-Träger-Sum-Types – der Mapping-Layer benötigt es.
    // Bei operationalen Sum-Types mit reichhaltigen Domänenoperationen: Match internal,
    // Consumer nutzen nur benannte Methoden.
    [ExcludeFromCoverageGate("compiler-generated fallback of a switch over a closed hierarchy (ADR-S040-1)")]
    public T Match<T>(Func<NonEmptyNormalizedString, T> onUrl, Func<T> onNone) => this switch
    {
        UrlCase u    => onUrl(u.Url),
        NoSourceCase => onNone(),
    };

    // explicit: Konvertierung nach string? verliert die Fallunterscheidung – nicht reversibel.
    // implicit: nur wenn verlustfrei und reversibel (z.B. NonEmptyNormalizedString → string).
    public static explicit operator string?(RecipeSource source) =>
        source.Match(onUrl: url => (string?)url, onNone: () => null);
}
```

**Variante B – `file`-scoped Subtypen + `private protected` Konstruktor:**

Wenn alle Operationen inklusive Transitionen als Extension Methods geführt werden sollen ([Reine Funktionen & Extension Methods](coding-guideline-csharp.md#CGC-pure-functions)), können Subtypen als top-level `file`-Records in derselben Datei definiert werden. Der Basiskonstruktor muss dann `private protected` sein – `private` würde den Aufruf durch top-level-Records verhindern. Damit kann ein weiterer Subtyp anderswo im Assembly entstehen; `closed` bezieht ihn in die Vollständigkeitsprüfung ein, `Match` bricht dann mit CS8509 statt still auf den Ausweich-Zweig zu fallen.

```csharp
// Server/Domain/ShoppingList.cs
file sealed record EmptyCase : ShoppingList;
file sealed record PopulatedCase(ImmutableList<ShoppingListItem> Items) : ShoppingList;

internal closed record ShoppingList
{
    private protected ShoppingList() { }

    public static ShoppingList Empty { get; } = new EmptyCase();

    [ExcludeFromCoverageGate("compiler-generated fallback of a switch over a closed hierarchy (ADR-S040-1)")]
    internal T Match<T>(Func<T> onEmpty, Func<ImmutableList<ShoppingListItem>, T> onPopulated) =>
        this switch
        {
            EmptyCase     => onEmpty(),
            PopulatedCase p => onPopulated(p.Items),
        };
}

// Extension Methods in derselben Datei – können file-scoped Subtypen direkt konstruieren
public static class ShoppingListExtensions
{
    public static ShoppingList Add(this ShoppingList list, ShoppingListItem item) =>
        list.Match(
            onEmpty: () => new PopulatedCase([item]),
            onPopulated: items => new PopulatedCase(items.Add(item))
        );
}
```

**Regeln:**
- Subtypen sind immer `private sealed record` (Variante A) oder `file sealed record` (Variante B). Öffentliche Subtypen sind **verboten**.
- Consumer greifen **ausschließlich** über `Match<T>` oder benannte Operationen zu – niemals `is`/`as`/`switch` auf Subtypen.
- Methoden auf dem Basistyp und Extension Methods nutzen **`Match<T>`** intern statt direktem `this switch` – so ist Exhaustiveness an einer Stelle zentriert. Ein neuer Subtyp bricht die `Match`-Signatur → alle Aufrufer bekommen Compile-Fehler.
- `Match<T>` ist **public** für Wert-Träger-Sum-Types (reine Zustands-Container, Mapping-Layer benötigt Zugriff). `Match<T>` ist **internal** für operationale Sum-Types.
- Konvertierungsoperatoren: **`implicit`** wenn verlustfrei und reversibel. **`explicit`** wenn Information verloren geht oder die Konvertierung nicht umkehrbar ist.
- Der Basistyp ist `closed` (C# 15): Ein `switch` über seine direkten Subtypen ist vollständig, ein fehlender Fall ist der Compile-Fehler CS8509. `Match<T>` hat deshalb **keinen** `_`-Arm und trägt `[ExcludeFromCoverageGate]` für den Ausweich-Zweig, den der Compiler trotzdem erzeugt (ADR-S040-1). Ein `switch` über ein **Enum** braucht den `_`-Arm weiterhin – dort ist er `SumType.Unreachable<T>()`, kein eigenes `throw`, keine eigene Stryker-Suppression; beides sitzt einmal in `Server/Types/SumType.cs`.
- **S3060 je Sum-Type-Datei unterdrücken:** SonarAnalyzer S3060 meldet den `this switch` in `Match<T>`, weil er polymorphen Dispatch will – der ist bewusst verworfen (ADR-S040-1). Pro Sum-Type-Datei einen `[<pfad>]`-Block mit `dotnet_diagnostic.S3060.severity = none` in `.editorconfig` anlegen (Vorlage: Block für `Server/Domain/Quantity.cs`), **nicht** projektweit – außerhalb von Sum-Types sind S3060-Treffer legitim.
- **Ausnahme:** `Result<T, <Konzept>Error>` (native C#-15-Union, ADR-S161-1) als Rückgabewert einer Operation, die fehlschlagen kann (`Create`, Zustandsübergang) – „Wert oder Fehler" aus vorhandenen Typen, ohne eigene Fälle ([Regeln in den Domänentyp, Meldungen an die Grenze](coding-guideline-csharp.md#CGC-regel-meldungen-an-die-grenze), Zugriff nach [ROP](csharp-rop.md#ROP-allgemein)). Ein Sum-Type mit **eigenen** Fällen ist immer ein `closed record` nach Variante A oder B, keine `union`.

Wenn ein Typ mehr als einen konzeptuell unterschiedlichen Zustand repräsentieren kann, ist ein Sum Type die richtige Modellierung.

<a id="SUM-consumer-pattern"></a>
### Consumer-Pattern: Sum Type im Endpoint

Consumer (Endpoints, Mapping-Layer) greifen ausschließlich über `.Match()` zu – niemals per `is`/`switch` auf private Subtypen:

```csharp
// ✅ Korrekt: Match in Endpoint/Mapping
var sourceString = recipe.Source.Match(
    onUrl: url => (string?)url.Value,
    onNone: () => null);

// ❌ Falsch: direkter Subtyp-Check (private Subtypen nicht sichtbar → Compilefehler)
if (recipe.Source is UrlCase u) ...
```
