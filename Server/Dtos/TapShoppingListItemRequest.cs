using System.Text.Json.Serialization;

namespace mahl.Server.Dtos;

// Body von PUT /api/shopping-list/items/{ingredientId}/check und …/uncheck (ADR-S166-1, ADR-S168-1):
// der Zeitpunkt des Tipps nach der Uhr des Geräts.
#pragma warning disable CA1812 // instantiated by ASP.NET Core model binding via reflection
// ADR-S166-1: fehlt `tappedAt`, antwortet der Server 400, statt den Tipp mit dem Default-Wert (Jahr 1) zu übernehmen.
internal sealed record TapShoppingListItemRequest([property: JsonRequired] DateTimeOffset TappedAt);
#pragma warning restore CA1812
