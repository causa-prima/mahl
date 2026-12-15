using System.Net;
using System.Net.Http.Json;
using AwesomeAssertions;
using mahl.Infrastructure.DatabaseTypes;
using mahl.Server.Tests.Helpers;
using Microsoft.EntityFrameworkCore;
using Xunit;

namespace mahl.Server.Tests;

[Collection(PostgresCollectionDefinition.Name)]
public class ShoppingListEndpointsTests(PostgresContainerFixture postgres) : EndpointsTestsBase(postgres)
{
    // Szenario: Eine noch nie gefüllte Einkaufsliste zeigt einen Hinweis
    [Fact]
    public async Task US201_HappyPath_GetShoppingList_NeverFilled_Returns200WithEmptyList()
    {
        // Given: das Rezept "Pfannkuchen" ist vorgemerkt, die Einkaufsliste ist leer (noch nie gefüllt)
        var pancake = ARecipe("Pfannkuchen");
        Db.Recipes.Add(pancake);
        Db.PlannedRecipes.Add(new PlannedRecipeDbType { RecipeId = pancake.Id });
        await Db.SaveChangesAsync(TestContext.Current.CancellationToken);

        // When
        var response = await Client.GetAsync("/api/shopping-list", TestContext.Current.CancellationToken);

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        var body = await response.Content.ReadFromJsonAsync<object[]>(TestContext.Current.CancellationToken);
        body.Should().BeEmpty();
    }

    // Szenario: Die Zutaten der vorgemerkten Rezepte alphabetisch auf die Einkaufsliste übernehmen
    [Fact]
    public async Task US201_HappyPath_PostGenerate_PlannedRecipes_Returns204AndListsTotalsAlphabetically()
    {
        // Given: Pfannkuchen und Kartoffelsuppe vorgemerkt, Linsensalat existiert ohne Vormerkung
        var pancake = await SeedRecipeAsync("Pfannkuchen", planned: true, ("Mehl", "g", 250m), ("Milch", "l", 0.5m), ("Eier", "Stück", 3m));
        var soup = await SeedRecipeAsync("Kartoffelsuppe", planned: true, ("Kartoffeln", "g", 1000m), ("Salz", "g", null));
        await SeedRecipeAsync("Linsensalat", planned: false, ("Linsen", "g", 200m));

        // When
        var response = await GenerateAsync();

        // Then: 204, genau diese Einträge in dieser Reihenfolge, die Vormerkungen sind unverändert
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(
            ("Eier", 3m, "Stück"),
            ("Kartoffeln", 1000m, "g"),
            ("Mehl", 250m, "g"),
            ("Milch", 0.5m, "l"),
            ("Salz", null, null));
        await AssertPlannedRecipesAsync(pancake.Id, soup.Id);
    }

    // Szenario: Dieselbe Zutat aus mehreren Rezepten steht einmal mit der Gesamtmenge da
    [Fact]
    public async Task US201_HappyPath_PostGenerate_SameIngredientInSeveralRecipes_ListsItOnceWithTotal()
    {
        // Given
        await SeedRecipeAsync("Pfannkuchen", planned: true, ("Mehl", "g", 250m), ("Milch", "l", 0.5m));
        await SeedRecipeAsync("Waffeln", planned: true, ("Mehl", "g", 300m), ("Butter", "g", 100m));

        // When
        var response = await GenerateAsync();

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(
            ("Butter", 100m, "g"),
            ("Mehl", 550m, "g"),
            ("Milch", 0.5m, "l"));
    }

    // Szenario: Die Einkaufsliste bleibt bis zum erneuten Übernehmen unverändert, das sie dann ersetzt
    [Fact]
    public async Task US201_HappyPath_PostGenerate_PlannedRecipesChangedAfterwards_KeepsSnapshotUntilNextGenerateReplacesIt()
    {
        // Given: übernommen mit Pfannkuchen und Kartoffelsuppe; danach Kartoffelsuppe nicht mehr, Linsensalat vorgemerkt
        await SeedRecipeAsync("Pfannkuchen", planned: true, ("Mehl", "g", 250m), ("Milch", "l", 0.5m));
        var soup = await SeedRecipeAsync("Kartoffelsuppe", planned: true, ("Kartoffeln", "g", 1000m), ("Salz", "g", null));
        var lentils = await SeedRecipeAsync("Linsensalat", planned: false, ("Linsen", "g", 200m));
        await GenerateAsync();
        Db.PlannedRecipes.Remove(await Db.PlannedRecipes.SingleAsync(p => p.RecipeId == soup.Id, TestContext.Current.CancellationToken));
        Db.PlannedRecipes.Add(new PlannedRecipeDbType { RecipeId = lentils.Id });
        await Db.SaveChangesAsync(TestContext.Current.CancellationToken);
        // Vorbedingung (erster Then-Schritt des Szenarios): bis zum erneuten Übernehmen zeigt die Liste die Momentaufnahme
        await AssertShoppingListAsync(
            ("Kartoffeln", 1000m, "g"),
            ("Mehl", 250m, "g"),
            ("Milch", 0.5m, "l"),
            ("Salz", null, null));

        // When
        var response = await GenerateAsync();

        // Then: zweiter Then-Schritt des Szenarios – die Liste ist durch die neue ersetzt
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(
            ("Linsen", 200m, "g"),
            ("Mehl", 250m, "g"),
            ("Milch", 0.5m, "l"));
    }

    // Szenario: Zutaten ohne Menge auf der Einkaufsliste
    // Beispiel: alle
    [Theory]
    [MemberData(nameof(NoQuantityCases))]
    public async Task US201_EdgeCase_PostGenerate_SameIngredientWithAndWithoutQuantity_ListsQuantityOnlyIfAnyGiven(
        string ingredient, string unit, decimal? pancakeQuantity, decimal? wafflesQuantity,
        decimal? expectedQuantity, string? expectedUnit)
    {
        // Given: Pfannkuchen und Waffeln vorgemerkt
        await SeedPancakesAndWafflesAsync(ingredient, unit, pancakeQuantity, wafflesQuantity);

        // When
        var response = await GenerateAsync();

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync((ingredient, expectedQuantity, expectedUnit));
    }

    // Zutat, Basiseinheit, Menge Pfannkuchen, Menge Waffeln, erwartete Menge, erwartete Einheit
    public static TheoryData<string, string, decimal?, decimal?, decimal?, string?> NoQuantityCases => new()
    {
        { "Zucker", "g", 50m, null, 50m, "g" },
        { "Zucker", "g", null, 50m, 50m, "g" },
        { "Salz", "g", null, null, null, null },
    };

    // Szenario: Gesamtmengen stehen in deutscher Schreibweise da
    // Beispiel: alle
    [Theory]
    [MemberData(nameof(TotalCases))]
    // Zwei Grundriss-Szenarien mit gleichem Ablauf, getrennt für die Traceability – Sonar S4144 meldete sonst die
    // identischen Rümpfe der beiden Theories.
#pragma warning disable S4144
    public async Task US201_EdgeCase_PostGenerate_SameIngredientInTwoRecipes_ListsExactDecimalTotal(
        string ingredient, string unit, decimal? pancakeQuantity, decimal? wafflesQuantity,
        decimal? expectedQuantity, string? expectedUnit)
#pragma warning restore S4144
    {
        // Given: Pfannkuchen und Waffeln vorgemerkt
        await SeedPancakesAndWafflesAsync(ingredient, unit, pancakeQuantity, wafflesQuantity);

        // When
        var response = await GenerateAsync();

        // Then: die Gesamtmenge ist die exakte Dezimalsumme (die Schreibweise macht der Client)
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync((ingredient, expectedQuantity, expectedUnit));
    }

    // Zutat, Basiseinheit, Menge Pfannkuchen, Menge Waffeln, erwartete Menge, erwartete Einheit. Auf dem Server sind
    // alle Zeilen nur Summen; was ihre Fälle unterscheidet („keine Nullen am Ende", „ganze Zahl ohne Komma"), prüft
    // erst die Schreibweise im Client.
    public static TheoryData<string, string, decimal?, decimal?, decimal?, string?> TotalCases => new()
    {
        { "Milch", "l", 0.1m, 0.2m, 0.3m, "l" },
        { "Milch", "l", 0.125m, 0.375m, 0.5m, "l" },
        { "Milch", "l", 0.5m, 0.5m, 1m, "l" },
        { "Milch", "l", 0.125m, 0.25m, 0.375m, "l" },
        { "Mehl", "g", 6000m, 5000m, 11000m, "g" },
    };

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: features/shopping-lists.feature, Abschnitt „Invarianten":
    // „Scheitert Übernehmen, bleibt die bisherige Einkaufsliste unverändert" (ADR-S154-2/-3: Ersetzen in einer
    // Transaktion). Die Summe überschreitet 99999,999; der Statuscode der Meldung ist ungeregelt (TD-S154-5)
    // und bleibt ungeprüft.
    // ADR-S106-3
    [Fact]
    public async Task PostGenerate_TotalExceedsLimit_Fails_KeepsPreviousShoppingList()
    {
        // Given: eine übernommene Liste, danach 11 vorgemerkte Rezepte mit je 9999,999 Mehl (Summe über 99999,999)
        var plannedIds = new List<Guid>
        {
            (await SeedRecipeAsync("Pfannkuchen", planned: true, ("Mehl", "g", 250m), ("Milch", "l", 0.5m))).Id,
        };
        await GenerateAsync();
        for (var number = 1; number <= 11; number++)
        {
            plannedIds.Add((await SeedRecipeAsync($"Mehlkuchen {number}", planned: true, ("Mehl", "g", 9999.999m))).Id);
        }

        // When
        var response = await GenerateAsync();

        // Then: kein Erfolg, Ausgangszustand – bisherige Liste in DB und GET, Vormerkungen unverändert
        response.IsSuccessStatusCode.Should().BeFalse();
        await AssertShoppingListAsync(
            ("Mehl", 250m, "g"),
            ("Milch", 0.5m, "l"));
        await AssertPlannedRecipesAsync([.. plannedIds]);
    }

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: features/shopping-lists.feature, Abschnitt „Regeln":
    // „Findet der Server beim Übernehmen keine Vormerkung …, wird die Einkaufsliste leer".
    // ADR-S106-3
    [Fact]
    public async Task PostGenerate_NoPlannedRecipesAnymore_Returns204AndEmptiesShoppingList()
    {
        // Given: eine übernommene Liste, danach alle Vormerkungen entfernt
        await SeedRecipeAsync("Pfannkuchen", planned: true, ("Mehl", "g", 250m));
        await GenerateAsync();
        await Db.PlannedRecipes.ExecuteDeleteAsync(TestContext.Current.CancellationToken);

        // When
        var response = await GenerateAsync();

        // Then
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(Array.Empty<ListedItem>());
    }

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: features/shopping-lists.feature, Abschnitt „Regeln":
    // „„Alphabetisch" heißt deutsche Sortierung wie bei allen Listen (ADR-S142-1): Umlaute beim Grundbuchstaben,
    // Klein- und Großschreibung ohne Vorrang." Trennschärfe wie bei
    // US904_HappyPath_GetIngredients_UmlautAndLowercaseNames_ReturnsAlphabeticallySorted: „basilikum" (klein) und
    // „Öl"/„Möhre" (Umlaut) sortieren nach Byte-Reihenfolge anders als nach de-x-icu.
    // ADR-S106-3
    [Fact]
    public async Task PostGenerate_UmlautAndLowercaseNames_ListsGermanAlphabetically()
    {
        // Given: ein vorgemerktes Rezept mit sieben Zutaten in nicht-alphabetischer Reihenfolge
        await SeedRecipeAsync("Gemüsepfanne", planned: true,
            ("Zwiebel", "Stück", 1m), ("Mohrrübe", "Stück", 2m), ("Öl", "ml", 30m), ("basilikum", "Bund", 1m),
            ("Möhre", "Stück", 3m), ("Mohn", "g", 10m), ("Apfel", "Stück", 4m));

        // When
        var response = await GenerateAsync();

        // Then: Namen in deutscher Alphabet-Reihenfolge
        response.StatusCode.Should().Be(HttpStatusCode.NoContent);
        await AssertShoppingListAsync(
            ("Apfel", 4m, "Stück"),
            ("basilikum", 1m, "Bund"),
            ("Mohn", 10m, "g"),
            ("Möhre", 3m, "Stück"),
            ("Mohrrübe", 2m, "Stück"),
            ("Öl", 30m, "ml"),
            ("Zwiebel", 1m, "Stück"));
    }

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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: features/shopping-lists-us-303.feature:
    // „Der zuletzt getippte Zustand eines Eintrags gewinnt … Eine ältere verwirft er still und antwortet wie bei Erfolg"
    // (ADR-S164-1, ADR-S166-1).
    // ADR-S106-3
    [Fact]
    public async Task PutCheck_OlderTappedAtThanStored_Returns204AndKeepsStoredCheckedAt()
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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: features/shopping-lists-us-303.feature, gleiche Regel,
    // Gegenprobe: ein jüngerer Tipp wird übernommen.
    // ADR-S106-3
    [Fact]
    public async Task PutCheck_NewerTappedAtThanStored_Returns204AndStoresNewerCheckedAt()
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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: features/shopping-lists-us-303.feature: „Ein durch
    // Übernehmen neu angelegter Eintrag hat noch keinen Änderungszeitpunkt; der erste Tipp gewinnt immer" – auch einer,
    // der weit vor „jetzt" liegt (Geräte-Uhr geht nach).
    // ADR-S106-3
    [Fact]
    public async Task PutCheck_FreshItemAndTappedAtFarInThePast_StoresIt()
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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: features/shopping-lists-us-303.feature:
    // „Der zuletzt getippte Zustand eines Eintrags gewinnt … Eine ältere verwirft er still und antwortet wie bei Erfolg"
    // (ADR-S164-1, ADR-S168-1): ein älteres Zurückholen nach einem neueren Abhaken.
    // ADR-S106-3
    [Fact]
    public async Task PutUncheck_OlderTappedAtThanStoredCheck_Returns204AndKeepsItChecked()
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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: gleiche Regel, umgekehrt: ein älteres Abhaken nach einem
    // neueren Zurückholen (ADR-S168-1: CheckedAt allein wüsste hier nichts mehr von der Änderung).
    // ADR-S106-3
    [Fact]
    public async Task PutCheck_OlderTappedAtThanStoredUncheck_Returns204AndKeepsItOpen()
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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: „… der erste Tipp gewinnt immer" – auch das Zurückholen
    // eines nie getippten Eintrags mit einem Zeitpunkt weit vor „jetzt"; es merkt sich den Zeitpunkt.
    // ADR-S106-3
    [Fact]
    public async Task PutUncheck_FreshItemAndTappedAtFarInThePast_StoresChangedAt()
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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: „nicht älter" (ADR-S168-1) – ein Tipp zum selben Zeitpunkt
    // wie die gespeicherte Änderung wird übernommen: Zurückholen nach Abhaken.
    // ADR-S106-3
    [Fact]
    public async Task PutUncheck_SameTappedAtAsStoredCheck_TakesItOver()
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

    // Kategorie „Vertrag aus dem Feature-Kopf", kein US-Tag: wie oben, Abhaken nach Zurückholen zum selben Zeitpunkt.
    // ADR-S106-3
    [Fact]
    public async Task PutCheck_SameTappedAtAsStoredUncheck_TakesItOver()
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

    private Task<HttpResponseMessage> GenerateAsync() =>
        Client.PostAsync("/api/shopping-list/generate", null, TestContext.Current.CancellationToken);

    // Legt Pfannkuchen und Waffeln mit je einer Menge derselben Zutat an und merkt beide vor.
    private async Task SeedPancakesAndWafflesAsync(
        string ingredient, string unit, decimal? pancakeQuantity, decimal? wafflesQuantity)
    {
        await SeedRecipeAsync("Pfannkuchen", planned: true, (ingredient, unit, pancakeQuantity));
        await SeedRecipeAsync("Waffeln", planned: true, (ingredient, unit, wafflesQuantity));
    }

    // Legt das Rezept an (Zutaten bei Bedarf, je Name einmal) und merkt es auf Wunsch vor.
    private async Task<RecipeDbType> SeedRecipeAsync(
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
    private Task AssertShoppingListAsync(params (string Name, decimal? Quantity, string? Unit)[] expected) =>
        AssertShoppingListAsync(expected.Select(e => new ListedItem(e.Name, e.Quantity, e.Unit)).ToArray());

    // Prüft GET (in dieser Reihenfolge) und DB (Full State, ohne Reihenfolge) aus einer Erwartungsliste.
    private async Task AssertShoppingListAsync(params ListedItem[] expected)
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

    private async Task AssertPlannedRecipesAsync(params Guid[] recipeIds) =>
        (await Db.PlannedRecipes.AsNoTracking().ToListAsync(TestContext.Current.CancellationToken))
            .Should().BeEquivalentTo(recipeIds.Select(id => new PlannedRecipeDbType { RecipeId = id }));

    private Task<List<ShoppingListItemDbType>> GetShoppingListItemsFromDbAsync() =>
        Db.ShoppingListItems.AsNoTracking().ToListAsync(TestContext.Current.CancellationToken);

    private Task<Guid> IngredientIdAsync(string name) =>
        Db.Ingredients.Where(i => i.Name == name).Select(i => i.Id).SingleAsync(TestContext.Current.CancellationToken);

    // Eine erwartete Zeile der Einkaufsliste (GET und DB). CheckedAt ist in GET und DB sichtbar, ChangedAt nur in der DB
    // (ADR-S168-1); beide ändern nur Checked (abgehakt) und Returned (zurückgeholt: offen, Änderung gemerkt).
    private sealed record ListedItem(string Name, decimal? Quantity, string? Unit)
    {
        public DateTimeOffset? CheckedAt { get; init; }
        public DateTimeOffset? ChangedAt { get; init; }

        public ListedItem Checked(DateTimeOffset tappedAt) => this with { CheckedAt = tappedAt, ChangedAt = tappedAt };

        public ListedItem Returned(DateTimeOffset tappedAt) => this with { CheckedAt = null, ChangedAt = tappedAt };
    }

    private sealed record ShoppingListItemResponse(
        Guid IngredientId, string Name, decimal? Quantity, string? Unit, DateTimeOffset? CheckedAt);
}
