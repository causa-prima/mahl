import { describe, it, expect, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { delay, http, HttpResponse } from 'msw'
import { server } from '../mocks/server'
import { renderApp } from '../test/renderApp'

// Registry der Lade-Suite (ADR-S112-5, Nachweis und Geltungsbereich): jede Seite, die Daten lädt (Kopf von
// features/loading.feature) – Gegenstück zu Client/e2e/pages/loadingPages.ts. Eine neue Seite, die Daten lädt,
// trägt sich in beiden ein. Zwei Registries statt einer gemeinsamen Quelle: E2E beschreibt die Seite über
// Page-Objects und Locator, die Komponentenebene über Texte – gemeinsam wären nur Pfade und Texte.
interface LoadingPage {
  // Teil des Testnamens (CROSS_Loading_<Typ>_<code>Loading_…).
  readonly code: string
  readonly path: string
  // Pfad des Abrufs, mit dem die Seite ihre Daten lädt.
  readonly loadPath: string
  // Überschrift, die die Seite sofort zeigt; keine, wenn die Seite bis zur Antwort leer bleibt (Detailansicht).
  readonly heading?: string
  // Was die Seite ohne Daten zeigt und beim Laden bzw. nach einem Ladefehler nie zeigen darf.
  readonly emptyText: string
  // Aktion des Leerzustands, soweit die Seite eine hat.
  readonly emptyLink?: string
}

const UNKNOWN_RECIPE_ID = '3f2b8c1e-0000-4000-8000-000000000999'

const LOADING_PAGES: readonly LoadingPage[] = [
  { code: 'Ingredients', path: '/ingredients', loadPath: '/api/ingredients', heading: 'Zutaten', emptyText: 'Noch keine Zutaten angelegt.' },
  { code: 'Recipes', path: '/recipes', loadPath: '/api/recipes', heading: 'Rezepte', emptyText: 'Noch keine Rezepte angelegt.' },
  {
    code: 'RecipeDetail',
    path: `/recipes/${UNKNOWN_RECIPE_ID}`,
    loadPath: `/api/recipes/${UNKNOWN_RECIPE_ID}`,
    emptyText: 'Rezept nicht gefunden.',
    emptyLink: 'Zur Rezept-Liste',
  },
  {
    code: 'PlannedRecipes',
    path: '/planned',
    loadPath: '/api/planned-recipes',
    heading: 'Vorgemerkt',
    emptyText: 'Noch keine Rezepte vorgemerkt.',
    emptyLink: 'Zur Rezept-Liste',
  },
  {
    code: 'ShoppingList',
    path: '/shopping-list',
    loadPath: '/api/shopping-list',
    heading: 'Einkaufsliste',
    emptyText: 'Die Einkaufsliste ist leer.',
    emptyLink: 'Zu den vorgemerkten Rezepten',
  },
]

// Die Überschrift belegt, dass die Seite gerendert hat – sonst bestünde „kein Leerzustand" auch auf einer leeren
// Seite. Die Detailansicht hat vor der Antwort keine; dort trägt das Warten auf den Abruf.
function expectHeadingAndNoEmptyState(page: LoadingPage) {
  const headings = page.heading === undefined ? [] : [page.heading]
  const emptyLinks = page.emptyLink === undefined ? [] : [page.emptyLink]
  headings.forEach((name) => { expect(screen.getByRole('heading', { level: 1, name })).toBeInTheDocument() })
  expect(screen.queryByText(page.emptyText)).not.toBeInTheDocument()
  emptyLinks.forEach((name) => { expect(screen.queryByRole('link', { name })).not.toBeInTheDocument() })
}

// @CROSS-loading
describe.each(LOADING_PAGES)('Laden: $code', (page) => {
  // Szenario: Während des Ladens erscheint kein Leerzustand
  it(`CROSS_Loading_Pending_${page.code}Loading_ResponsePending_ShowsNoEmptyState`, async () => {
    // Given: der Server antwortet noch nicht
    const requested = vi.fn()
    server.use(http.get(page.loadPath, async () => {
      requested()
      await delay('infinite')
    }))

    // When: ich zur Seite navigiere
    renderApp(page.path)

    // Then: der Abruf lief; die Seite zeigt keinen Leerzustand
    await waitFor(() => { expect(requested).toHaveBeenCalled() })
    expectHeadingAndNoEmptyState(page)
  })

  // Szenario: Ein Ladefehler zeigt nie den Leerzustand
  // Zum Fehler wird die 500 über ihren leeren Body, der sich nicht als JSON lesen lässt – den Statuscode
  // wertet der Abruf noch nicht aus. Ohne das Warten auf das Ende des Abrufs prüfte "nicht da" vor der Antwort.
  it(`CROSS_Loading_Error_${page.code}Loading_ServerError_NeverShowsEmptyState`, async () => {
    // Given: der Abruf schlägt mit 500 fehl
    const requested = vi.fn()
    server.use(http.get(page.loadPath, () => {
      requested()
      return new HttpResponse(null, { status: 500 })
    }))

    // When: ich zur Seite navigiere
    const { queryClient } = renderApp(page.path)

    // Then: der Abruf lief und ist abgeschlossen; die Seite zeigt keinen Leerzustand
    await waitFor(() => { expect(requested).toHaveBeenCalled() })
    await waitFor(() => { expect(queryClient.isFetching()).toBe(0) })
    expectHeadingAndNoEmptyState(page)
  })
})
