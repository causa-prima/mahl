using System.Collections.Concurrent;
using mahl.Infrastructure;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.FileProviders;
using Microsoft.Extensions.Logging;

namespace mahl.Server.Tests.Helpers;

// ADR-S105-1: verbindet den Test-Host mit der Postgres-Datenbank des Testlaufs (ADR-S137-2) statt EF-InMemory.
// ADR-S150-2: Server/wwwroot ist Build-Output und nicht eingecheckt – der Test-Host bekommt deshalb ein
// eigenes Web-Root mit einer Test-index.html und einem Asset, statt sich auf einen vorhandenen Client-Build zu verlassen.
internal sealed class TestWebApplicationFactory(string connectionString) : WebApplicationFactory<Program>
{
    public const string IndexHtml = "<!doctype html><html><body>test-index-marker</body></html>";
    public const string AssetJs = "console.log('test-asset-marker');";
    public const string AssetPath = "/assets/x.js";

    private readonly string _webRoot = Directory.CreateTempSubdirectory("mahl-webroot-").FullName;

    // Jeder EF-Befehl mit seinem SQL („Executed DbCommand …"): für Tests, die prüfen, was die DB statt .NET ausführt,
    // und – mit `dotnet-test --sql-log <Datei>`, das die Variable setzt – zum Nachlesen in einer Datei. Die Konsole
    // des Test-Hosts erreicht die Ausgabe von `dotnet test` nicht.
    private const string SqlLogFileVariable = "MAHL_TEST_SQL_LOG";
    private static readonly string? SqlLogFile = Environment.GetEnvironmentVariable(SqlLogFileVariable);
    private static readonly Lock SqlLogFileLock = new();

    private readonly ConcurrentQueue<string> _executedSql = new();

    public IReadOnlyCollection<string> ExecutedSql => _executedSql;

    private void RecordSql(string message)
    {
        _executedSql.Enqueue(message);
        if (SqlLogFile is null)
            return;
        lock (SqlLogFileLock)
            File.AppendAllText(SqlLogFile, message + Environment.NewLine);
    }

    private void CreateWebRoot()
    {
        var assetFile = Path.Combine(_webRoot, AssetPath.TrimStart('/'));
        Directory.CreateDirectory(Path.GetDirectoryName(assetFile)!);
        File.WriteAllText(Path.Combine(_webRoot, "index.html"), IndexHtml);
        File.WriteAllText(assetFile, AssetJs);
    }

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        CreateWebRoot();
        builder.UseWebRoot(_webRoot);

        builder.ConfigureServices((context, services) =>
        {
            // UseWebRoot setzt nur WebRootPath, nicht den WebRootFileProvider der Umgebung – der zeigte sonst
            // weiter auf das echte Server/wwwroot und der Fallback lieferte dessen index.html.
            context.HostingEnvironment.WebRootFileProvider = new PhysicalFileProvider(_webRoot);

            var descriptor = services.SingleOrDefault(
                d => d.ServiceType == typeof(DbContextOptions<MahlDbContext>));
            if (descriptor is not null)
                services.Remove(descriptor);

            services.AddDbContext<MahlDbContext>(options => options
                .UseNpgsql(connectionString)
                .LogTo(RecordSql, [DbLoggerCategory.Database.Command.Name], LogLevel.Information));
        });
    }

    protected override void Dispose(bool disposing)
    {
        base.Dispose(disposing);
        if (disposing && Directory.Exists(_webRoot))
            Directory.Delete(_webRoot, recursive: true);
    }
}
