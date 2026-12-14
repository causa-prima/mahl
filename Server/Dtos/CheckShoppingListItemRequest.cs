using System.Text.Json.Serialization;

namespace mahl.Server.Dtos;

// Body von PUT /api/shopping-list/items/{ingredientId}/check (ADR-S166-1): der Zeitpunkt des Tipps nach der Uhr des Geräts.
#pragma warning disable CA1812 // instantiated by ASP.NET Core model binding via reflection
// ADR-S166-1: fehlt `tappedAt`, antwortet der Server 400 statt mit dem Default-Wert (Jahr 1) abzuhaken.
internal sealed record CheckShoppingListItemRequest([property: JsonRequired] DateTimeOffset TappedAt);
#pragma warning restore CA1812
