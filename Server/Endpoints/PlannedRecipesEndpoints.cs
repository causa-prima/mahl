using mahl.Infrastructure;
using mahl.Infrastructure.DatabaseTypes;
using Microsoft.EntityFrameworkCore;

namespace mahl.Server.Endpoints;

internal static class PlannedRecipesEndpoints
{
    internal static void MapPlannedRecipesEndpoints(this WebApplication app)
    {
        var group = app.MapGroup($"{ApiRoutes.Prefix}/planned-recipes");
        // Stryker disable once Statement,String : Tag name has no routing or behavioral impact (ADR-S136-1)
        group.WithTags("PlannedRecipes");

        // ADR-S153-1: GET listet die vorgemerkten Rezepte.
        // Sortierung und Projektion: RecipeListQuery.OrderedSummaries.
        group.MapGet(
            "",
            async (MahlDbContext db, CancellationToken ct) =>
                Results.Ok(await db.PlannedRecipes
                    .Join(db.Recipes, p => p.RecipeId, r => r.Id, (_, r) => r)
                    .OrderedSummaries()
                    .ToListAsync(ct)));

        // ADR-S153-1: Vormerken setzt einen Zielzustand und ist idempotent – ein schon vorgemerktes Rezept
        // antwortet wie beim ersten Mal 204 (Wettlauf zweier gleichzeitiger Vormerkungen: PlanRecipeAsync).
        group.MapPut(
            "{recipeId:guid}",
            async (Guid recipeId, MahlDbContext db, CancellationToken ct) =>
            {
                await db.PlanRecipeAsync(recipeId, ct);
                return Results.NoContent();
            });

        // ADR-S153-1 / ADR-S000-5: Entfernen ist idempotent (204, auch wenn nicht vorgemerkt), ohne If-Match.
        group.MapDelete(
            "{recipeId:guid}",
            async (Guid recipeId, MahlDbContext db, CancellationToken ct) =>
            {
                await db.UnplanRecipeAsync(recipeId, ct);
                return Results.NoContent();
            });
    }
}

// ADR-S166-2: Schreibender Datenzugriff der Vormerkungen, per EF Core LINQ, nur von diesen Endpoints genutzt.
file static class PlannedRecipeCommands
{
    // ADR-S166-2: Idempotent – ein schon vorgemerktes Rezept bleibt unverändert. Prüfen und Einfügen sind zwei
    // Schritte ohne Fehlerbehandlung für den Wettlauf: Der Primärschlüssel sichert ab, der Verlierer antwortet 500.
    internal static async Task PlanRecipeAsync(this MahlDbContext db, Guid recipeId, CancellationToken ct)
    {
        if (await db.PlannedRecipes.AnyAsync(p => p.RecipeId == recipeId, ct))
        {
            return;
        }

        db.PlannedRecipes.Add(new PlannedRecipeDbType { RecipeId = recipeId });
        await db.SaveChangesAsync(ct);
    }

    // Idempotent (ADR-S000-5): ein nicht vorgemerktes Rezept löscht nichts. Ein einzelnes Statement, kein Check-then-Delete.
    internal static async Task UnplanRecipeAsync(this MahlDbContext db, Guid recipeId, CancellationToken ct) =>
        await db.PlannedRecipes
            .Where(p => p.RecipeId == recipeId)
            .ExecuteDeleteAsync(ct);
}
