import { defineConfig, devices } from '@playwright/test'

// Sichtprüfung bei Handybreite (`playwright-test --handybreite <px>`): Der Wrapper setzt die
// Breite per Umgebungsvariable; jeder Test läuft dann schmal und zeichnet einen Trace mit
// einem Bild je Aktion auf. Ohne Variable bleibt alles beim Desktop-Viewport.
const handybreite = Number(process.env.MAHL_HANDYBREITE) || undefined
const sichtpruefung = handybreite
  ? { viewport: { width: handybreite, height: 800 }, trace: 'on' as const }
  : {}

export default defineConfig({
  testDir: './e2e',
  // workers: 1 – harte Serialisierung. Die E2E-DB-Isolation (ADR-S084-4 Addendum) teilt sich EINE
  // mahl_e2e-DB und leert sie per-Test; parallele Worker (Playwright-Default über Dateien hinweg) würden
  // sich gegenseitig die Daten wegtrunken. Bis eine per-Worker-DB existiert, bleibt der Lauf single-worker.
  workers: 1,
  use: {
    baseURL: 'http://localhost:5173',
    // Beleg für seltene, nicht reproduzierbare Ausreißer: Der Trace (DOM, Netzwerk, Konsole) bleibt nur bei
    // einem Fehlschlag liegen, in test-results/<test>/trace.zip.
    trace: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], ...sichtpruefung },
    },
  ],
  // Poka-Yoke (ADR-S084-4) gegen "E2E testet gegen veraltetes Backend": Playwright besitzt den
  // Backend-Lebenszyklus. reuseExistingServer:false erzwingt einen FRISCHEN Build/Start
  // aus dem Quellcode pro Lauf -> es kann kein stale Prozess (mit altem Code) still
  // mitgetestet werden. Die url (/api/ingredients) ist nur Readiness-Probe: Playwright
  // wartet bis sie 200 liefert -> verifiziert DB-Verbindung und waermt EF/JIT (mindert
  // zugleich das Cold-Start-Race). Laeuft bereits ein Backend auf 5059, schlaegt der
  // Start mit Port-Konflikt fehl (lauter Abbruch statt stillem Reuse) - gewollt.
  // Vite ebenso, Grund am Vite-Eintrag.
  webServer: [
    {
      // --no-launch-profile: launchSettings.json würde sonst ASPNETCORE_ENVIRONMENT=Development erzwingen
      // und die hier gesetzte E2E-Umgebung überschreiben. Ohne Profil greift die inherited env unten.
      command: 'dotnet run --project ../Server --no-launch-profile',
      url: 'http://localhost:5059/api/ingredients',
      // ASPNETCORE_ENVIRONMENT=E2E (ADR-S084-4 Addendum): eigene DB mahl_e2e (appsettings.E2E.json), Schema-Migrate
      // + Reset-Endpoint beim Start (Program.cs-Guard) -> per-Test-DB-Isolation, dev/prod unberührt.
      env: { ASPNETCORE_URLS: 'http://localhost:5059', ASPNETCORE_ENVIRONMENT: 'E2E' },
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      // ADR-S084-4 Addendum: Mit gültigem Cache (node_modules/.vite/deps) entdeckt Vite einen neu importierten
      // Bibliotheks-Pfad (etwa eine MUI-Komponente) erst beim Laden und lädt die Seite danach komplett neu –
      // mitten im Test. --force bündelt beim Start alle statischen Importe vorab; das wirkt nur bei einem
      // frisch gestarteten Vite, daher kein Reuse (ein eigener Vite auf 5173 bricht den Start laut ab).
      command: 'npm run dev -- --force',
      url: 'http://localhost:5173',
      reuseExistingServer: false,
    },
  ],
})
