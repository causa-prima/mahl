import type { Locator, Page } from '@playwright/test'
import { UNKNOWN_RECIPE_ID } from '../api/recipesApi'
import { noPlannedRecipesHint } from './plannedRecipesPage'
import { emptyShoppingListHint } from './shoppingListPage'

// Registry der Lade-Suite (ADR-S112-5, Geltungsbereich): jede Seite, die Daten lädt (Kopf von
// features/loading.feature). loading.spec.ts läuft gegen jede eingetragene Seite. Eine neue Seite, die Daten
// lädt, trägt sich hier ein.
export interface LoadingPageDefinition {
  // Seitenname für den describe-Titel.
  readonly name: string
  // Adresse der Seite im Browser.
  readonly path: string
  // Pfad der Anfrage, mit der die Seite ihre Daten lädt – die Suite hält sie zurück.
  readonly loadPath: string
  // Was die Seite bei leerem Bestand zeigt und während des Ladens nie zeigen darf.
  emptyState(page: Readonly<Page>): Locator
}

export const LOADING_PAGES: readonly LoadingPageDefinition[] = [
  {
    name: 'Zutaten',
    path: '/ingredients',
    loadPath: '/api/ingredients',
    emptyState: (page) => page.getByText('Noch keine Zutaten angelegt.'),
  },
  {
    name: 'Rezept-Liste',
    path: '/recipes',
    loadPath: '/api/recipes',
    emptyState: (page) => page.getByText('Noch keine Rezepte angelegt.'),
  },
  {
    // Ohne Rezepte gibt es keine bekannte Id; der Leerzustand der Detailansicht ist „Rezept nicht gefunden.“.
    name: 'Detailansicht',
    path: `/recipes/${UNKNOWN_RECIPE_ID}`,
    loadPath: `/api/recipes/${UNKNOWN_RECIPE_ID}`,
    emptyState: (page) => page.getByText('Rezept nicht gefunden.'),
  },
  {
    name: 'Vorgemerkt',
    path: '/planned',
    loadPath: '/api/planned-recipes',
    emptyState: noPlannedRecipesHint,
  },
  {
    name: 'Einkaufsliste',
    path: '/shopping-list',
    loadPath: '/api/shopping-list',
    emptyState: emptyShoppingListHint,
  },
]
