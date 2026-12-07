using System.Collections.Immutable;
using mahl.Server.Types;

namespace mahl.Server;

// Kombinatoren für Result (csharp-rop.md). Jeder Typparameter, der in ein Result eingeht, trägt `notnull` –
// die Bedingung von Result selbst (Server/Types/Result.cs).
internal static class ResultExtensions
{
    public static Result<TOut, TError> Map<TIn, TOut, TError>(
        this Result<TIn, TError> source, Func<TIn, TOut> map)
        where TIn : notnull where TOut : notnull where TError : notnull =>
        source.Match<Result<TOut, TError>>(ok => map(ok), err => err);

    public static Result<TOut, TError> Bind<TIn, TOut, TError>(
        this Result<TIn, TError> source, Func<TIn, Result<TOut, TError>> bind)
        where TIn : notnull where TOut : notnull where TError : notnull =>
        source.Match(ok => bind(ok), err => err);

    public static Result<T, TError> MapError<T, TErrorIn, TError>(
        this Result<T, TErrorIn> source, Func<TErrorIn, TError> mapError)
        where T : notnull where TErrorIn : notnull where TError : notnull =>
        source.Match<Result<T, TError>>(ok => ok, err => mapError(err));

    public static async Task<Result<TOut, TError>> BindAsync<TIn, TOut, TError>(
        this Result<TIn, TError> source, Func<TIn, Task<Result<TOut, TError>>> bind)
        where TIn : notnull where TOut : notnull where TError : notnull =>
        await source.Match(
            async ok => await bind(ok),
            err => Task.FromResult<Result<TOut, TError>>(err));

    // Applicative-Kombinator für Collect-All (ADR-S119-2). Bind kann strukturell nicht sammeln – es
    // schließt beim ersten Fehler kurz. Collect wertet beide Eingänge unabhängig aus und
    // konkateniert deren Fehler; nur so bleibt die Fehlermenge auf dem Gleis, statt den Fehlerkanal
    // per MapError(_ => …) durch parallel berechneten Zustand zu ersetzen (csharp-rop.md).
    // Ein Overload je Arity; höhere Stelligkeiten erst, wenn ein Aufrufer sie fordert.
    public static Result<TOut, IReadOnlyList<TError>> Collect<T1, T2, TOut, TError>(
        Result<T1, TError> first, Result<T2, TError> second, Func<T1, T2, TOut> combine)
        where T1 : notnull where T2 : notnull where TOut : notnull where TError : notnull =>
        first.Match(
            ok1 => second.Match<Result<TOut, IReadOnlyList<TError>>>(
                ok2 => combine(ok1, ok2),
                error2 => new[] { error2 }),
            error1 => second.Match<Result<TOut, IReadOnlyList<TError>>>(
                _ => new[] { error1 },
                error2 => new[] { error1, error2 }));

    // Collect für Eingänge, die selbst schon mehrere Fehler tragen (z.B. alle fehlerhaften Schritte einer
    // Liste). Eigener Name statt Overload von Collect: mit gleicher Stelligkeit wäre die Auswahl zwischen
    // beiden von der Typinferenz abhängig (TError = IReadOnlyList<…> passte auf beide).
    public static Result<TOut, IReadOnlyList<TError>> CollectMany<T1, T2, TOut, TError>(
        Result<T1, IReadOnlyList<TError>> first, Result<T2, IReadOnlyList<TError>> second, Func<T1, T2, TOut> combine)
        where T1 : notnull where T2 : notnull where TOut : notnull where TError : notnull =>
        first.Match(
            ok1 => second.Match<Result<TOut, IReadOnlyList<TError>>>(
                ok2 => combine(ok1, ok2),
                errors2 => errors2),
            errors1 => second.Match<Result<TOut, IReadOnlyList<TError>>>(
                _ => errors1,
                errors2 => errors1.Concat(errors2).ToList()));

    // Sammelt die Ergebnisse einer Liste: alle Werte, oder alle Fehler (Reihenfolge der Liste).
    // Ein Durchlauf mit Buildern: die Zahl der Elemente ist nicht begrenzt, ein Falten über CollectMany
    // kopierte je Element Array und Fehlerliste (quadratisch).
    public static Result<ImmutableArray<T>, IReadOnlyList<TError>> CollectAll<T, TError>(
        IEnumerable<Result<T, TError>> results)
        where T : notnull where TError : notnull
    {
        var values = ImmutableArray.CreateBuilder<T>();
        var errors = new List<TError>();
        foreach (var result in results)
        {
            result.Switch(value => values.Add(value), error => errors.Add(error));
        }

        return errors.Count == 0
            ? values.ToImmutable()
            : errors;
    }

    public static async Task<TResult> MatchAsync<T, TError, TResult>(
        this Task<Result<T, TError>> source, Func<T, TResult> onSuccess, Func<TError, TResult> onError)
        where T : notnull where TError : notnull =>
        (await source).Match(onSuccess, onError);
}
