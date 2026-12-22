using System.Net;
using System.Net.Http.Json;
using AwesomeAssertions;
using mahl.Server.Tests.Helpers;
using Xunit;

namespace mahl.Server.Tests;

// Abhaken und Zurückholen eines Eintrags (US-303); Übernehmen und Lesen der Liste: ShoppingListEndpointsTests.
[Collection(PostgresCollectionDefinition.Name)]
public class ShoppingListCheckOffEndpointsTests(PostgresContainerFixture postgres)
    : ShoppingListEndpointsTestsBase(postgres)
{
    // Szenario: Einen Eintrag abhaken
    [Fact]
    public async Task US303_HappyPath_PutCheck_OpenItem_Returns204AndListsItWithCheckedAt()
    {
        // Given: Pfannkuchen vorgemerkt und übernommen – alle Einträge offen
        await SeedGeneratedPancakesAsync();
        var tappedAt = At("2026-03-01T10:00:00.000Z");

        // When
        var response = await PutCheckAsync("Mehl", tappedAt);

        // Then: 204, nur Mehl trägt den Zeitpunkt, die Reihenfolge nach Namen bleibt
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Checked(tappedAt), Milk, Salt);
    }

    // Szenario: Zuletzt Abgehaktes steht im Bereich „Abgehakt" zuerst
    [Fact]
    public async Task US303_HappyPath_PutCheck_SeveralItems_ListsEachWithItsOwnCheckedAt()
    {
        // Given
        await SeedGeneratedPancakesAsync();
        var eggsAt = At("2026-03-01T10:00:00.000Z");
        var saltAt = At("2026-03-01T10:00:01.000Z");
        var flourAt = At("2026-03-01T10:00:02.000Z");

        // When
        var responses = new[]
        {
            await PutCheckAsync("Eier", eggsAt), await PutCheckAsync("Salz", saltAt), await PutCheckAsync("Mehl", flourAt),
        };

        // Then
        responses.Select(r => r.StatusCode).Should().AllBeEquivalentTo(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs.Checked(eggsAt), Flour.Checked(flourAt), Milk, Salt.Checked(saltAt));
    }

    // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    // Eine ältere Anfrage verwirft der Server still und antwortet wie bei Erfolg (ADR-S164-1, ADR-S166-1).
    [Fact]
    public async Task US303_EdgeCase_PutCheck_OlderTappedAtThanStored_Returns204AndKeepsStoredCheckedAt()
    {
        // Given: Mehl ist zum späteren Zeitpunkt abgehakt
        await SeedGeneratedPancakesAsync();
        var later = At("2026-03-01T10:00:05.000Z");
        await PutCheckAsync("Mehl", later);

        // When: der ältere Tipp trifft danach ein
        var response = await PutCheckAsync("Mehl", At("2026-03-01T10:00:04.000Z"));

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Checked(later), Milk, Salt);
    }

    // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    // Gegenprobe: ein jüngerer Tipp wird übernommen.
    [Fact]
    public async Task US303_EdgeCase_PutCheck_NewerTappedAtThanStored_Returns204AndStoresNewerCheckedAt()
    {
        // Given
        await SeedGeneratedPancakesAsync();
        await PutCheckAsync("Mehl", At("2026-03-01T10:00:04.000Z"));
        var newer = At("2026-03-01T10:00:05.000Z");

        // When
        var response = await PutCheckAsync("Mehl", newer);

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Checked(newer), Milk, Salt);
    }

    // Szenario: Direkt nach dem Übernehmen zählt der erste Tipp, auch wenn die Uhr des Geräts nachgeht
    // Auch ein Tipp, der weit vor „jetzt" liegt.
    [Fact]
    public async Task US303_EdgeCase_PutCheck_FreshItemAndTappedAtFarInThePast_StoresIt()
    {
        // Given: eben übernommen, Eintrag ohne Zeitpunkt
        await SeedGeneratedPancakesAsync();
        var past = At("2000-01-01T00:00:00.000Z");

        // When
        var response = await PutCheckAsync("Salz", past);

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour, Milk, Salt.Checked(past));
    }

    // Szenario: Einen abgehakten Eintrag zurückholen
    [Fact]
    public async Task US303_HappyPath_PutUncheck_CheckedItem_Returns204AndListsItOpenWithChangedAt()
    {
        // Given: Pfannkuchen mit Eiern, Mehl, Milch, Salz und Zucker übernommen; nacheinander Eier, Salz und Milch abgehakt
        await SeedGeneratedAsync(("Eier", "Stück", 3m), ("Mehl", "g", 250m), ("Milch", "l", 0.5m), ("Salz", "g", null),
            ("Zucker", "g", 100m));
        var eggsAt = At("2026-03-01T10:00:00.000Z");
        var milkAt = At("2026-03-01T10:00:02.000Z");
        await PutCheckAsync("Eier", eggsAt);
        await PutCheckAsync("Salz", At("2026-03-01T10:00:01.000Z"));
        await PutCheckAsync("Milch", milkAt);
        var uncheckedAt = At("2026-03-01T10:00:03.000Z");

        // When: Salz zurückgeholt
        var response = await PutUncheckAsync("Salz", uncheckedAt);

        // Then: 204; Salz ist offen und merkt sich den Zeitpunkt des Zurückholens, alles andere bleibt
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs.Checked(eggsAt), Flour, Milk.Checked(milkAt), Salt.Returned(uncheckedAt), Sugar);
    }

    // Szenario: Ein erneut abgehakter Eintrag steht im Bereich „Abgehakt" wieder zuerst
    [Fact]
    public async Task US303_EdgeCase_PutCheck_AfterUncheck_ListsItCheckedAgainWithNewCheckedAt()
    {
        // Given: Pfannkuchen mit Eiern, Mehl und Milch übernommen; nacheinander Eier und Mehl abgehakt
        await SeedGeneratedAsync(("Eier", "Stück", 3m), ("Mehl", "g", 250m), ("Milch", "l", 0.5m));
        var flourAt = At("2026-03-01T10:00:01.000Z");
        var checkedAgainAt = At("2026-03-01T10:00:03.000Z");
        await PutCheckAsync("Eier", At("2026-03-01T10:00:00.000Z"));
        await PutCheckAsync("Mehl", flourAt);

        // When: Eier zurückgeholt und wieder abgehakt
        var responses = new[]
        {
            await PutUncheckAsync("Eier", At("2026-03-01T10:00:02.000Z")), await PutCheckAsync("Eier", checkedAgainAt),
        };

        // Then: 204; Eier tragen den neuen Abhak-Zeitpunkt (jünger als der von Mehl, daher im Bereich „Abgehakt" zuerst)
        responses.Select(r => r.StatusCode).Should().AllBeEquivalentTo(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs.Checked(checkedAgainAt), Flour.Checked(flourAt), Milk);
    }

    // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    // Ein älteres Zurückholen nach einem neueren Abhaken (ADR-S164-1, ADR-S168-1).
    [Fact]
    public async Task US303_EdgeCase_PutUncheck_OlderTappedAtThanStoredCheck_Returns204AndKeepsItChecked()
    {
        // Given: Mehl ist zum späteren Zeitpunkt abgehakt
        await SeedGeneratedPancakesAsync();
        var checkedAt = At("2026-03-01T10:00:05.000Z");
        await PutCheckAsync("Mehl", checkedAt);

        // When
        var response = await PutUncheckAsync("Mehl", At("2026-03-01T10:00:04.000Z"));

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Checked(checkedAt), Milk, Salt);
    }

    // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    // Umgekehrt: ein älteres Abhaken nach einem neueren Zurückholen (ADR-S168-1: CheckedAt allein wüsste hier nichts
    // mehr von der Änderung).
    [Fact]
    public async Task US303_EdgeCase_PutCheck_OlderTappedAtThanStoredUncheck_Returns204AndKeepsItOpen()
    {
        // Given: Mehl ist abgehakt und zum späteren Zeitpunkt zurückgeholt
        await SeedGeneratedPancakesAsync();
        await PutCheckAsync("Mehl", At("2026-03-01T10:00:00.000Z"));
        var uncheckedAt = At("2026-03-01T10:00:05.000Z");
        await PutUncheckAsync("Mehl", uncheckedAt);

        // When
        var response = await PutCheckAsync("Mehl", At("2026-03-01T10:00:04.000Z"));

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Returned(uncheckedAt), Milk, Salt);
    }

    // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    // Ein älteres Zurückholen nach einem neueren Zurückholen: Der Eintrag ist in beiden Fällen offen, aber ein
    // zurückgestellter Zeitpunkt ließe danach ein Abhaken gewinnen, das älter ist als das neuere Zurückholen (ADR-S168-1).
    [Fact]
    public async Task US303_EdgeCase_PutUncheck_OlderTappedAtThanStoredUncheck_Returns204AndKeepsStoredChangedAt()
    {
        // Given: Mehl ist zum späteren Zeitpunkt zurückgeholt
        await SeedGeneratedPancakesAsync();
        var later = At("2026-03-01T10:00:05.000Z");
        await PutUncheckAsync("Mehl", later);

        // When: das ältere Zurückholen trifft danach ein
        var response = await PutUncheckAsync("Mehl", At("2026-03-01T10:00:04.000Z"));

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Returned(later), Milk, Salt);
    }

    // Szenario: Direkt nach dem Übernehmen zählt der erste Tipp, auch wenn die Uhr des Geräts nachgeht
    // Auch das Zurückholen eines nie getippten Eintrags mit einem Zeitpunkt weit vor „jetzt"; es merkt sich den
    // Zeitpunkt.
    [Fact]
    public async Task US303_EdgeCase_PutUncheck_FreshItemAndTappedAtFarInThePast_StoresChangedAt()
    {
        // Given: eben übernommen, Eintrag ohne Zeitpunkt
        await SeedGeneratedPancakesAsync();
        var past = At("2000-01-01T00:00:00.000Z");

        // When
        var response = await PutUncheckAsync("Salz", past);

        // Then: bleibt offen, ChangedAt gesetzt
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour, Milk, Salt.Returned(past));
    }

    // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    // „nicht älter" (ADR-S168-1) – ein Tipp zum selben Zeitpunkt wie die gespeicherte Änderung wird übernommen:
    // Zurückholen nach Abhaken.
    [Fact]
    public async Task US303_EdgeCase_PutUncheck_SameTappedAtAsStoredCheck_TakesItOver()
    {
        // Given
        await SeedGeneratedPancakesAsync();
        var sameInstant = At("2026-03-01T10:00:00.000Z");
        await PutCheckAsync("Mehl", sameInstant);

        // When
        var response = await PutUncheckAsync("Mehl", sameInstant);

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Returned(sameInstant), Milk, Salt);
    }

    // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    // Wie oben, Abhaken nach Zurückholen zum selben Zeitpunkt.
    [Fact]
    public async Task US303_EdgeCase_PutCheck_SameTappedAtAsStoredUncheck_TakesItOver()
    {
        // Given
        await SeedGeneratedPancakesAsync();
        var sameInstant = At("2026-03-01T10:00:00.000Z");
        await PutUncheckAsync("Mehl", sameInstant);

        // When
        var response = await PutCheckAsync("Mehl", sameInstant);

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Checked(sameInstant), Milk, Salt);
    }

    // ADR-S166-1 (kein US-Tag, technische API-Entscheidung; ADR-S106-3 „Protokoll-/Infrastruktur-Mechanik"):
    // Der Tipp-Zeitpunkt ist „ISO-8601 mit Zeitzone" – derselbe Augenblick in anderer Schreibweise ist derselbe Zeitpunkt.
    [Fact]
    public async Task PutCheck_TappedAtWithUtcOffset_StoresSameInstant()
    {
        // Given
        await SeedGeneratedPancakesAsync();

        // When: 12:00 bei +02:00 ist 10:00 UTC
        var response = await PutCheckAsync("Mehl", At("2026-03-01T12:00:00.000+02:00"));

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour.Checked(At("2026-03-01T10:00:00.000Z")), Milk, Salt);
    }

    // ADR-S166-1, ADR-S168-1 (kein US-Tag, technische API-Entscheidung; ADR-S106-3 „Protokoll-/Infrastruktur-Mechanik"):
    // „Antwort immer 204 … ohne Eintrag zu dieser Zutat" – Existenz wird nicht unterschieden, für Abhaken wie Zurückholen.
    [Theory]
    [InlineData("check")]
    [InlineData("uncheck")]
    public async Task PutTap_IngredientNotOnShoppingList_Returns204AndChangesNothing(string action)
    {
        // Given: eine übernommene Liste; die Zutat Linsen steht nicht darauf
        await SeedGeneratedPancakesAsync();
        var lentils = AnIngredient("Linsen");
        Db.Ingredients.Add(lentils);
        await Db.SaveChangesAsync(TestContext.Current.CancellationToken);

        // When
        var response = await PutTapAsync(action, lentils.Id, At("2026-03-01T10:00:00.000Z"));

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Eggs, Flour, Milk, Salt);
    }

    // ADR-S166-1, ADR-S168-1 (kein US-Tag, technische API-Entscheidung; ADR-S106-3 „Protokoll-/Infrastruktur-Mechanik"):
    // Fehlt `tappedAt` im Body, antwortet der Server 400 und ändert nichts – statt mit dem Default-Wert (Jahr 1) zu
    // übernehmen; für Abhaken wie Zurückholen.
    [Theory]
    [InlineData("check")]
    [InlineData("uncheck")]
    public async Task PutTap_TappedAtMissingInBody_Returns400AndChangesNothing(string action)
    {
        // Given
        await SeedGeneratedPancakesAsync();
        var ingredientId = await IngredientIdAsync("Mehl");

        // When
        using var body = new StringContent("{}", System.Text.Encoding.UTF8, "application/json");
        var response = await Client.PutAsync(
            $"/api/shopping-list/items/{ingredientId}/{action}", body, TestContext.Current.CancellationToken);

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        await AssertShoppingListAsync(Eggs, Flour, Milk, Salt);
    }

    private Task SeedGeneratedPancakesAsync() =>
        SeedGeneratedAsync(("Eier", "Stück", 3m), ("Mehl", "g", 250m), ("Milch", "l", 0.5m), ("Salz", "g", null));

    // Merkt ein Rezept „Pfannkuchen" mit diesen Zutaten vor und übernimmt es auf die Einkaufsliste.
    private async Task SeedGeneratedAsync(params (string Name, string Unit, decimal? Quantity)[] ingredients)
    {
        await SeedRecipeAsync("Pfannkuchen", planned: true, ingredients);
        await GenerateAsync();
    }

    // Offene Einträge der übernommenen Pfannkuchen-Liste; mit Checked/Returned wird ein Eintrag zum erwarteten Zustand.
    // Die Eingaben stehen getrennt als Rezept-Zutaten im Seed: Salz hat dort eine Einheit, auf der Liste ohne Menge keine.
    private static readonly ListedItem Eggs = new("Eier", 3m, "Stück");
    private static readonly ListedItem Flour = new("Mehl", 250m, "g");
    private static readonly ListedItem Milk = new("Milch", 0.5m, "l");
    private static readonly ListedItem Salt = new("Salz", null, null);
    private static readonly ListedItem Sugar = new("Zucker", 100m, "g");

    private static DateTimeOffset At(string iso8601) => DateTimeOffset.Parse(iso8601, System.Globalization.CultureInfo.InvariantCulture);

    private async Task<HttpResponseMessage> PutCheckAsync(string ingredientName, DateTimeOffset tappedAt) =>
        await PutCheckAsync(await IngredientIdAsync(ingredientName), tappedAt);

    private Task<HttpResponseMessage> PutCheckAsync(Guid ingredientId, DateTimeOffset tappedAt) =>
        PutTapAsync("check", ingredientId, tappedAt);

    private async Task<HttpResponseMessage> PutUncheckAsync(string ingredientName, DateTimeOffset tappedAt) =>
        await PutTapAsync("uncheck", await IngredientIdAsync(ingredientName), tappedAt);

    // action: "check" (Abhaken) oder "uncheck" (Zurückholen) – beide haben denselben Vertrag (ADR-S168-1).
    private Task<HttpResponseMessage> PutTapAsync(string action, Guid ingredientId, DateTimeOffset tappedAt) =>
        Client.PutAsJsonAsync(
            $"/api/shopping-list/items/{ingredientId}/{action}", new { tappedAt }, TestContext.Current.CancellationToken);
}
