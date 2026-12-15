using mahl.Infrastructure;
using mahl.Infrastructure.DatabaseTypes;
using mahl.Server.Dtos;
using Microsoft.EntityFrameworkCore;

namespace mahl.Server.Endpoints;

internal static class ShoppingListEndpoints
{
    internal static void MapShoppingListEndpoints(this WebApplication app)
    {
        var group = app.MapGroup($"{ApiRoutes.Prefix}/shopping-list");
        // Stryker disable once Statement,String : Tag name has no routing or behavioral impact (ADR-S136-1)
        group.WithTags("ShoppingList");

        // ADR-S154-3: Name und Einheit kommen aus der Zutat, sortiert wie die Zutaten-Liste (ADR-S142-1).
        // ADR-S020-1: ohne Menge sind Menge und Einheit beide null.
        group.MapGet(
            "",
            async (MahlDbContext db, CancellationToken ct) =>
                Results.Ok(await db.Ingredients
                    .OrderedByName()
                    .Join(
                        db.ShoppingListItems,
                        ingredient => ingredient.Id,
                        item => item.IngredientId,
                        (ingredient, item) => new ShoppingListItemDto(
                            ingredient.Id, ingredient.Name, item.Quantity,
                            item.Quantity == null ? null : ingredient.BaseUnit, item.CheckedAt))
                    .ToListAsync(ct)));

        // ADR-S166-1: Abhaken setzt einen Zielzustand mit dem Tipp-Zeitpunkt; immer 204 (übernommen, als älter
        // verworfen oder ohne Eintrag), ohne Existenzprüfung.
        group.MapPut(
            "items/{ingredientId:guid}/check",
            async (Guid ingredientId, TapShoppingListItemRequest request, MahlDbContext db, CancellationToken ct) =>
            {
                await db.CheckShoppingListItemAsync(ingredientId, request.TappedAt, ct);
                return Results.NoContent();
            });

        // ADR-S168-1: Zurückholen mit demselben Body und denselben Antworten wie das Abhaken.
        group.MapPut(
            "items/{ingredientId:guid}/uncheck",
            async (Guid ingredientId, TapShoppingListItemRequest request, MahlDbContext db, CancellationToken ct) =>
            {
                await db.UncheckShoppingListItemAsync(ingredientId, request.TappedAt, ct);
                return Results.NoContent();
            });

        // ADR-S154-2/-3: Übernehmen liest die Vormerkungen auf dem Server und ersetzt die Liste; 204 ohne Body.
        group.MapPost(
            "generate",
            async (MahlDbContext db, CancellationToken ct) =>
            {
                await db.ReplaceShoppingListFromPlannedRecipesAsync(ct);
                return Results.NoContent();
            });
    }
}

// ADR-S166-2: Schreibender Datenzugriff der Einkaufsliste, per EF Core LINQ, nur von diesen Endpoints genutzt.
file static class ShoppingListCommands
{
    // ADR-S164-1 / ADR-S166-1: Der zuletzt getippte Zustand gewinnt. Eine Anweisung entscheidet, kein Check-then-Update
    // (Bedingung: WhereTapOnIngredientWins, ADR-S168-1). Ein älterer Tipp oder eine unbekannte Zutat ändert nichts – der Aufrufer
    // unterscheidet das nicht.
    internal static Task CheckShoppingListItemAsync(
        this MahlDbContext db, Guid ingredientId, DateTimeOffset tappedAt, CancellationToken ct) =>
        db.TapShoppingListItemAsync(ingredientId, tappedAt, isChecked: true, ct);

    // ADR-S168-1: Zurückholen setzt den Eintrag offen; ChangedAt merkt sich den Tipp wie beim Abhaken.
    internal static Task UncheckShoppingListItemAsync(
        this MahlDbContext db, Guid ingredientId, DateTimeOffset tappedAt, CancellationToken ct) =>
        db.TapShoppingListItemAsync(ingredientId, tappedAt, isChecked: false, ct);

    private static async Task TapShoppingListItemAsync(
        this MahlDbContext db, Guid ingredientId, DateTimeOffset tappedAt, bool isChecked, CancellationToken ct)
    {
        // Npgsql schreibt timestamptz nur mit Offset 0.
        var tappedAtUtc = tappedAt.ToUniversalTime();
        DateTimeOffset? checkedAt = isChecked ? tappedAtUtc : null;
        await db.ShoppingListItems.WhereTapOnIngredientWins(ingredientId, tappedAtUtc)
            .ExecuteUpdateAsync(
                s => s.SetProperty(i => i.CheckedAt, checkedAt).SetProperty(i => i.ChangedAt, tappedAtUtc), ct);
    }

    // ADR-S168-1: Der Eintrag dieser Zutat, sofern der Tipp ihn überschreiben darf – er wurde noch nie getippt (der erste
    // Tipp gewinnt immer), oder der Tipp ist nicht älter als die gespeicherte Änderung.
    private static IQueryable<ShoppingListItemDbType> WhereTapOnIngredientWins(
        this IQueryable<ShoppingListItemDbType> items, Guid ingredientId, DateTimeOffset tappedAtUtc) =>
        items.Where(i => i.IngredientId == ingredientId && (i.ChangedAt == null || i.ChangedAt <= tappedAtUtc));

    // ADR-S154-3 / ADR-S166-2: Übernehmen liest und ersetzt die Einkaufsliste in einer Transaktion. Gleichzeitiges
    // Übernehmen sichert der Primärschlüssel ab (kein Anwendungszweig); die Grenze numeric(8,3) prüft die Datenbank
    // beim Einfügen (ADR-S154-2) – scheitert sie, bleibt die bisherige Liste.
    internal static async Task ReplaceShoppingListFromPlannedRecipesAsync(this MahlDbContext db, CancellationToken ct)
    {
        await using var transaction = await db.Database.BeginTransactionAsync(ct);
        var needs = await db.PlannedRecipes
            .Join(db.RecipeIngredients, p => p.RecipeId, ri => ri.RecipeId, (_, ri) => new { ri.IngredientId, ri.Quantity })
            .ToListAsync(ct);

        await db.ShoppingListItems.ExecuteDeleteAsync(ct);
        db.ShoppingListItems.AddRange(needs
            .GroupBy(n => n.IngredientId)
            .Select(g => new ShoppingListItemDbType
            {
                IngredientId = g.Key,
                Quantity = TotalQuantity(g.Select(n => n.Quantity)),
            }));
        await db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
    }

    // ADR-S020-1: „ohne Menge" (null) zählt als 0; nur wenn alle Vorkommen ohne Menge sind, bleibt die Summe ohne Menge.
    private static decimal? TotalQuantity(IEnumerable<decimal?> quantities)
    {
        var all = quantities.ToList();
        return all.Any(q => q is not null) ? all.Sum(q => q ?? 0) : null;
    }
}
