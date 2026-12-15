import type { ResultAsync } from 'neverthrow'
import type { ApiError } from '../types/apiError'
import type { IngredientId } from '../domain/ingredient'
import type { RecipeIngredient } from '../domain/recipe'
import type { Tap } from '../domain/shoppingList'
import { conditionalGetJson } from './conditionalGet'
import { jsonHeaders, sendRequest } from './sendRequest'

// ADR-S154-3, ADR-S166-1: je Eintrag { ingredientId, name, quantity, unit, checkedAt } – quantity und unit beide null
// ohne Menge (ADR-S020-1), checkedAt null für offene Einträge, sonst der Tipp-Zeitpunkt (ISO-8601 mit Zeitzone).
// Die Reihenfolge liefert der Server (ADR-S142-1). null heißt „offen“ wie DeletedAt (ADR-S000-6) – die Form des
// Servers, bewusst ohne eigene Union für offen/abgehakt.
export type ShoppingListItem = RecipeIngredient & {
  readonly ingredientId: IngredientId
  readonly checkedAt: string | null
}

export function fetchShoppingList(): ResultAsync<readonly ShoppingListItem[], ApiError> {
  // ADR-S084-3: GET nutzt HTTP-Conditional-Requests (If-None-Match / 304).
  return conditionalGetJson<readonly ShoppingListItem[]>('/api/shopping-list')
}

// ADR-S154-3: Übernehmen ist ein POST ohne Body (204); der Server liest die Vormerkungen selbst.
export const generateShoppingList = (): ResultAsync<Response, ApiError> => sendRequest('POST', '/api/shopping-list/generate')

// ADR-S166-1, ADR-S168-1: Abhaken und Zurückholen sind je ein PUT auf die Zutat-Id, die Aktion ist das letzte Segment
// der Route; im Body steht der Tipp-Zeitpunkt. Der Server antwortet immer 204.
export function tapShoppingListItem(tap: Tap): ResultAsync<Response, ApiError> {
  const url = `/api/shopping-list/items/${encodeURIComponent(tap.ingredientId)}/${tap.action}`
  return sendRequest('PUT', url, { headers: jsonHeaders, body: JSON.stringify({ tappedAt: tap.tappedAt }) })
}
