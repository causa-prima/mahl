namespace mahl.Infrastructure.DatabaseTypes;

// ADR-S154-3: Ein Eintrag je Zutat – die Zutat-Id ist Primär- und Fremdschlüssel. Name und Einheit kommen beim
// Lesen aus der Zutat.
public class ShoppingListItemDbType
{
    public Guid IngredientId { get; set; }
    // ADR-S154-2: Gesamtmenge in der Basiseinheit, numeric(8,3); NULL = ohne Menge (ADR-S020-1).
    public decimal? Quantity { get; set; }
    // ADR-S166-1: NULL = offen, sonst der Zeitpunkt des Abhak-Tipps (Uhr des Geräts). Übernehmen lässt die Spalte aus –
    // ein neuer Eintrag ist offen.
    public DateTimeOffset? CheckedAt { get; set; }
    // ADR-S168-1: Zeitpunkt der letzten übernommenen Änderung (Abhaken oder Zurückholen), gegen den ADR-S164-1
    // vergleicht; NULL = noch nie getippt (Übernehmen lässt die Spalte aus). Wird nicht ausgeliefert.
    public DateTimeOffset? ChangedAt { get; set; }
}
