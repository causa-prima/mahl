import type { Page } from '@playwright/test'
import { test, expect } from './fixtures'
import { armServerFaultViaApi } from './api/faultApi'
import { holdNextRequest } from './holdRequest'
import { LOADING_PAGES } from './pages/loadingPages'

// Querschnitts-Suite (ADR-S112-5, Nachweis-Schicht) zu features/loading.feature: läuft einmal je Seite der
// Registry pages/loadingPages.ts. Vertreter im Feature ist die Rezept-Liste; die Testnamen tragen das Präfix
// CROSS_Loading_<Typ> (e2e-testing.md, Traceability) und unterscheiden sich je Seite über den describe-Titel.

// „Erscheint nie" hat kein sichtbares Gegenstück, auf das der Test warten könnte: Nach der Fehlerantwort
// rendert die Seite erst, wenn der Client sie verarbeitet hat. Ohne dieses Warten prüfte die Assertion
// womöglich vor dem Rendern und bestünde auch dann, wenn der Leerzustand danach erscheint
// (Vakuitäts-Falle, coding-guideline-typescript.md, Negativ-Assertions). Zwei Animation-Frames statt einer
// festen Zeit: Der Render, den die Antwort auslöst, ist danach gemalt. Als Ausdruck im Browser, weil die
// E2E-Typen keine DOM-Bibliothek kennen (tsconfig.playwright.json).
async function waitForRender(page: Readonly<Page>): Promise<void> {
  await page.evaluate('new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
}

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

    // Szenario: Ein Ladefehler zeigt nie den Leerzustand
    test('CROSS_Loading_Error_ServerError_NeverShowsEmptyState', async ({ page, request }) => {
      // Given: es sind keine Einträge vorhanden (leere Datenbank vor jedem Test, fixtures.ts)
      // And: das Backend antwortet beim Laden der Seite mit einem Serverfehler
      await armServerFaultViaApi(request, 'GET', definition.loadPath)
      const loadResponse = page.waitForResponse((response) => new URL(response.url()).pathname === definition.loadPath)

      // When: ich zur Seite navigiere
      await page.goto(definition.path)

      // Then: nach der Antwort erscheint der Leerzustand nicht
      const response = await loadResponse
      expect(response.status(), 'die Lade-Anfrage muss am scharfgestellten Fehler scheitern').toBe(500)
      await response.finished()
      await waitForRender(page)
      await expect(definition.emptyState(page)).toBeHidden()
    })
  })
})
