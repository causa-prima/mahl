import { test, expect } from './fixtures'
import { holdNextRequest } from './holdRequest'
import { LOADING_PAGES } from './pages/loadingPages'

// Querschnitts-Suite (ADR-S112-5, Nachweis-Schicht) zu features/loading.feature: läuft einmal je Seite der
// Registry pages/loadingPages.ts. Vertreter im Feature ist die Rezept-Liste; die Testnamen tragen das Präfix
// CROSS_Loading_<Typ> (e2e-testing.md, Traceability) und unterscheiden sich je Seite über den describe-Titel.

LOADING_PAGES.forEach((definition) => {
  test.describe(`${definition.name}: Laden`, () => {
    // Szenario: Während des Ladens erscheint kein Leerzustand
    test('CROSS_Loading_Pending_ResponsePending_ShowsEmptyStateOnlyAfterLoading', async ({ page }) => {
      // Given: es sind keine Einträge vorhanden (leere Datenbank vor jedem Test, fixtures.ts);
      // die Lade-Anfrage der Seite wird zurückgehalten, damit „solange sie lädt" kein Wettlauf ist
      const load = await holdNextRequest(page, definition.loadPath, 'GET')

      // When: ich zur Seite navigiere
      await page.goto(definition.path)

      // Then: solange die Seite lädt, erscheint der Leerzustand nicht
      await load.arrived
      await expect(definition.emptyState(page)).toBeHidden()

      // And: danach erscheint der Leerzustand
      await load.complete()
      await expect(definition.emptyState(page)).toBeVisible()
    })
  })
})
