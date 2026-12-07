namespace mahl.Server.Types;

// Default arm of a switch over an enum (ADR-S040-1): C# 15 has no closed enums, so such a switch needs
// `_ => SumType.Unreachable<T>()` although every declared member is handled. Switches over closed records
// and unions have no `_`-arm. The single Stryker suppression lives here instead of at every arm.
internal static class SumType
{
    // Stryker disable once String : "Unreachable." message in the structurally unreachable enum default arm (ADR-S018-2)
    [ExcludeFromCoverageGate("structurally unreachable enum default arm (ADR-S040-1)")]
    public static T Unreachable<T>() => throw new InvalidOperationException("Unreachable.");
}
