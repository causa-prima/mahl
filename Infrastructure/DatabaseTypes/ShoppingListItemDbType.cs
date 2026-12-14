namespace mahl.Infrastructure.DatabaseTypes;

// ADR-S154-3: Ein Eintrag je Zutat – die Zutat-Id ist Primär- und Fremdschlüssel. Name und Einheit kommen beim
// Lesen aus der Zutat.
public class ShoppingListItemDbType
{
    public Guid IngredientId { get; set; }
    // ADR-S154-2: Gesamtmenge in der Basiseinheit, numeric(8,3); NULL = ohne Menge (ADR-S020-1).
    public decimal? Quantity { get; set; }
    // ADR-S166-1: NULL = offen, sonst der Zeitpunkt des Tipps (Uhr des Geräts); zugleich Zeitpunkt der letzten
    // Änderung, gegen den ADR-S164-1 vergleicht. Übernehmen lässt die Spalte aus – ein neuer Eintrag ist offen.
    public DateTimeOffset? CheckedAt { get; set; }
}
