namespace mahl.Server.Types;

// Ergebnis einer Operation, die fehlschlagen kann: ein Wert oder ein Fehler (ADR-S161-1). Native C#-15-Union –
// die Fälle sind vorhandene Typen, die implizit konvertieren (`return name;`, `return IngredientNameError.Empty;`).
// Zugriff nur über Match und die Kombinatoren in ResultExtensions (csharp-rop.md), kein switch beim Aufrufer:
// Dort erzeugte der Compiler je Methode den Ausweich-Zweig für den leeren Standardwert.
internal union Result<T, TError>(T, TError)
    where T : notnull
    where TError : notnull
{
    // default(Result) ist leer und fällt auf den compiler-erzeugten Ausweich-Zweig (SwitchExpressionException).
    // Über die Fall-Konvertierungen nicht herstellbar – deshalb aus der Coverage ausgenommen (ADR-S040-1).
    [ExcludeFromCoverageGate("compiler-generated fallback for an empty default union, unreachable via the case conversions (ADR-S040-1)")]
    public TOut Match<TOut>(Func<T, TOut> onOk, Func<TError, TOut> onError) => this switch
    {
        T ok => onOk(ok),
        TError error => onError(error),
    };

    [ExcludeFromCoverageGate("compiler-generated fallback for an empty default union, unreachable via the case conversions (ADR-S040-1)")]
    public void Switch(Action<T> onOk, Action<TError> onError)
    {
        switch (this)
        {
            case T ok:
                onOk(ok);
                break;
            case TError error:
                onError(error);
                break;
        }
    }
}
