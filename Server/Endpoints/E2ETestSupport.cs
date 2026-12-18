using mahl.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace mahl.Server.Endpoints;

// E2E-Test-Support: AUSSCHLIESSLICH in der E2E-Umgebung aktiviert (Guard in Program.cs) – existiert in
// dev/prod nicht. Gibt der E2E-Suite per-Test-Isolation gegen eine echte Postgres (mahl_e2e). Motivation,
// Strategie (eigene DB, TRUNCATE statt DROP, generische Ableitung) und Abgrenzung zu EF-InMemory:
// ADR-S084-4 Addendum (docs/history/adr.md).
//
// Bewusst als EIGENE Methode (nicht inline in Program.<Main>$): die relationalen APIs (MigrateAsync,
// ExecuteSqlRawAsync) liegen im Microsoft.EntityFrameworkCore.Relational-Assembly. Direkt in Main müsste
// der Test-Host (WebApplicationFactory, InMemory) dieses Assembly schon beim JIT von Main auflösen – auch
// wenn der E2E-Branch nie läuft – und mit FileNotFoundException scheitern. Als Methode JITtet der Body
// erst beim tatsächlichen E2E-Aufruf.
internal static class E2ETestSupport
{
    internal static async Task UseE2ETestSupportAsync(this WebApplication app)
    {
        // Schema pro Lauf NEU provisionieren (ADR-S105-1/-2: InitialCreate wurde um den funktionalen
        // LOWER(name)-Unique-Index ergänzt; MigrateAsync würde eine bereits angewandte, geänderte
        // Migration NICHT erneut ausführen). EnsureDeletedAsync vor MigrateAsync erzwingt einen frischen
        // Schema-Stand pro Lauf. Nur für die dedizierte E2E-DB (mahl_e2e) vertretbar, niemand sonst nutzt sie.
        using (var scope = app.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<MahlDbContext>();
            await db.Database.EnsureDeletedAsync();
            await db.Database.MigrateAsync();
        }

        FaultRequest? armedFault = null;

        // ADR-S112-3 Punkt 3: Der nächste Request mit genau dieser Methode und diesem Pfad wirft in der echten
        // Pipeline; danach ist der Fehler verbraucht. Es gibt nur einen Slot: Ein zweites Scharfstellen ersetzt
        // das erste – mehr braucht bisher kein Test. Die Middleware steht nach UseCollectionETag (Program.cs),
        // der Endpoint-Teil der Pipeline folgt ihr. Kein Server.Tests-Test: Die Umgebung "E2E" löscht und
        // migriert mahl_e2e (ADR-S084-4), die Datei ist von Stryker ausgenommen; die E2E-Suite belegt sie.
        app.Use(async (context, next) =>
        {
            var fault = Volatile.Read(ref armedFault);
            if (fault is not null && fault.Matches(context.Request)
                && Interlocked.CompareExchange(ref armedFault, null, fault) == fault)
            {
                throw new InvalidOperationException("E2E-Fault: absichtlich ausgelöster Serverfehler.");
            }

            await next(context);
        });

        app.MapPost($"{ApiRoutes.Prefix}/test/fault", (FaultRequest request) =>
        {
            Volatile.Write(ref armedFault, request);
            return Results.NoContent();
        });

        // Leert vor jedem Test ALLE Tabellen (Playwright beforeEach) -> leere DB je Test. Begründung
        // TRUNCATE statt DROP / RESTART IDENTITY / CASCADE: ADR-S084-4 Addendum. Reset-Logik geteilt mit
        // Server.Tests (ADR-S105-1): Infrastructure.DatabaseResetExtensions. Ein nicht ausgelöster Fehler wird
        // mit abgeräumt, damit er nicht in den nächsten Test hineinwirkt.
        app.MapPost($"{ApiRoutes.Prefix}/test/reset", async (MahlDbContext db) =>
        {
            Volatile.Write(ref armedFault, null);
            await db.TruncateAllTablesAsync();
            return Results.NoContent();
        });
    }

#pragma warning disable CA1812 // instantiated by ASP.NET Core model binding via reflection
    internal sealed record FaultRequest(string Method, string Path)
    {
        internal bool Matches(HttpRequest request) =>
            HttpMethods.Equals(request.Method, Method) && request.Path == new PathString(Path);
    }
#pragma warning restore CA1812
}
