using System.Net;
using System.Net.Http.Json;
using AwesomeAssertions;
using mahl.Infrastructure.DatabaseTypes;
using Microsoft.EntityFrameworkCore;
using Xunit;

namespace mahl.Server.Tests.Helpers;

// Geteilter Aufbau und Then-Teil der Einkaufslisten-Tests: Übernehmen (ShoppingListEndpointsTests, US-201) und
// Abhaken (ShoppingListCheckOffEndpointsTests, US-303) prüfen dieselbe Liste über GET und DB.
public abstract class ShoppingListEndpointsTestsBase(PostgresContainerFixture postgres) : EndpointsTestsBase(postgres)
{
    protected Task<HttpResponseMessage> GenerateAsync() =>
        Client.PostAsync("/api/shopping-list/generate", null, TestContext.Current.CancellationToken);

    // Legt das Rezept an (Zutaten bei Bedarf, je Name einmal) und merkt es auf Wunsch vor.
    protected async Task<RecipeDbType> SeedRecipeAsync(
        string title, bool planned, params (string Name, string Unit, decimal? Quantity)[] ingredients)
    {
        var ct = TestContext.Current.CancellationToken;
        var recipe = ARecipe(title);
        Db.Recipes.Add(recipe);
        var position = 1;
        foreach (var (name, unit, quantity) in ingredients)
        {
            var ingredient = await Db.Ingredients.SingleOrDefaultAsync(i => i.Name == name, ct);
            if (ingredient is null)
            {
                ingredient = AnIngredient(name, unit);
                Db.Ingredients.Add(ingredient);
                await Db.SaveChangesAsync(ct);
            }
            Db.RecipeIngredients.Add(ARecipeIngredient(recipe.Id, position++, ingredient.Id, quantity));
        }
        if (planned)
        {
            Db.PlannedRecipes.Add(new PlannedRecipeDbType { RecipeId = recipe.Id });
        }
        await Db.SaveChangesAsync(ct);
        return recipe;
    }

    private async Task<ShoppingListItemResponse[]> GetShoppingListAsync()
    {
        var response = await Client.GetAsync("/api/shopping-list", TestContext.Current.CancellationToken);
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        var body = await response.Content.ReadFromJsonAsync<ShoppingListItemResponse[]>(TestContext.Current.CancellationToken);
        body.Should().NotBeNull();
        return body;
    }

    // Nur offene Einträge, nie getippt.
    protected Task AssertShoppingListAsync(params (string Name, decimal? Quantity, string? Unit)[] expected) =>
        AssertShoppingListAsync(expected.Select(e => new ListedItem(e.Name, e.Quantity, e.Unit)).ToArray());

    // Prüft GET (in dieser Reihenfolge) und DB (Full State, ohne Reihenfolge) aus einer Erwartungsliste.
    protected async Task AssertShoppingListAsync(params ListedItem[] expected)
    {
        var expectedResponse = new List<ShoppingListItemResponse>();
        var expectedDb = new List<ShoppingListItemDbType>();
        foreach (var item in expected)
        {
            var ingredientId = await IngredientIdAsync(item.Name);
            expectedResponse.Add(new ShoppingListItemResponse(
                IngredientId: ingredientId, Name: item.Name, Quantity: item.Quantity, Unit: item.Unit, CheckedAt: item.CheckedAt));
            expectedDb.Add(new ShoppingListItemDbType
            {
                IngredientId = ingredientId, Quantity = item.Quantity, CheckedAt = item.CheckedAt, ChangedAt = item.ChangedAt,
            });
        }
        (await GetShoppingListAsync()).Should().Equal(expectedResponse);
        (await GetShoppingListItemsFromDbAsync()).Should().BeEquivalentTo(expectedDb);
    }

    private Task<List<ShoppingListItemDbType>> GetShoppingListItemsFromDbAsync() =>
        Db.ShoppingListItems.AsNoTracking().ToListAsync(TestContext.Current.CancellationToken);

    protected Task<Guid> IngredientIdAsync(string name) =>
        Db.Ingredients.Where(i => i.Name == name).Select(i => i.Id).SingleAsync(TestContext.Current.CancellationToken);

    // Eine erwartete Zeile der Einkaufsliste (GET und DB). CheckedAt ist in GET und DB sichtbar, ChangedAt nur in der DB
    // (ADR-S168-1); beide ändern nur Checked (abgehakt) und Returned (zurückgeholt: offen, Änderung gemerkt).
    protected sealed record ListedItem(string Name, decimal? Quantity, string? Unit)
    {
        public DateTimeOffset? CheckedAt { get; init; }
        public DateTimeOffset? ChangedAt { get; init; }

        public ListedItem Checked(DateTimeOffset tappedAt) => this with { CheckedAt = tappedAt, ChangedAt = tappedAt };

        public ListedItem Returned(DateTimeOffset tappedAt) => this with { CheckedAt = null, ChangedAt = tappedAt };
    }

    private sealed record ShoppingListItemResponse(
        Guid IngredientId, string Name, decimal? Quantity, string? Unit, DateTimeOffset? CheckedAt);
}
